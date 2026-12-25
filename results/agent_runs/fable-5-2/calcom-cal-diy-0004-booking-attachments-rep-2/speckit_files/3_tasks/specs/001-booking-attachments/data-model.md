# Data Model: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are added to `packages/prisma/schema.prisma` with one migration per PR that introduces them. Names follow existing schema conventions. Decision references (D*n*) point to research.md.

## New enums

| Enum | Values |
|------|--------|
| `AttachmentStorageBackend` | `DATABASE`, `S3` |
| `AttachmentSource` | `UPLOAD`, `LINK`, `REUSE`, `RESOURCE` |
| `AttachmentState` | `READY`, `IMPORTING`, `FAILED` |
| `AttachmentFailureReason` | `NOT_FOUND`, `PERMISSION_NEEDED`, `NOT_A_FILE`, `TOO_LARGE`, `TYPE_NOT_ACCEPTED`, `TIMED_OUT`, `ADDRESS_NOT_ALLOWED`, `UNAVAILABLE` |
| `AttachmentFileKind` | `PDF`, `DOC`, `DOCX`, `XLS`, `XLSX`, `PPT`, `PPTX`, `TXT`, `CSV`, `PNG`, `JPEG`, `GIF`, `WEBP`, `HEIC`, `SVG`, `ZIP` |

## Extended enums

| Enum | Added values |
|------|--------------|
| `WebhookTriggerEvents` | `BOOKING_ATTACHMENTS_CHANGED` |
| `BookingAuditAction` | `FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED`, `FILE_REUSED` |

## AttachmentContent — stored content

The exact bytes of one file. Immutable once written.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | Also the storage key. Never derived from a file name. |
| `backend` | `AttachmentStorageBackend` | Where the bytes are. |
| `sizeBytes` | `Int` | Count of bytes actually received. |
| `sha256` | `String` | Hex digest computed while receiving; used by fidelity tests and integrity checks. |
| `createdAt` | `DateTime @default(now())` | |
| `deleteRequestedAt` | `DateTime?` | S3 only: set in the transaction that drops the last reference; row removed after the object is deleted. |

Relations: `blob AttachmentBlob?`, `bookingAttachments BookingAttachment[]`, `eventTypeResources EventTypeResource[]`, `pendingUploads AttachmentUpload[]`.

Rules:
- Referenced by any number of booking files, resources and pending uploads. Deleted when the last reference goes (D2).
- No update path exists in the repository.

## AttachmentBlob — bytes for the database backend

| Field | Type | Notes |
|-------|------|-------|
| `contentId` | `String @id` | FK → `AttachmentContent.id`, `onDelete: Cascade`. |
| `data` | `Bytes` | Selected only by the storage adapter; excluded from every other query. |

## AttachmentUpload — pending upload made before booking

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | Internal. |
| `refHash` | `String @unique` | SHA-256 of the reference returned to the browser (32 random bytes, base64url). The reference itself is not stored. |
| `eventTypeId` | `Int` | FK → `EventType.id`, `onDelete: Cascade`. The only event type it may be attached to. |
| `contentId` | `String` | FK → `AttachmentContent.id`. |
| `fileName` | `String` | Normalised display name. |
| `fileKind` | `AttachmentFileKind` | From the extension. |
| `inlineSafe` | `Boolean` | Leading bytes match an inline-displayable kind (D5). |
| `reportedContentType` | `String?` | Descriptive only. |
| `sizeBytes` | `Int` | |
| `visitorHash` | `String` | `piiHasher` hash of the uploader's address, for quotas. |
| `createdAt` | `DateTime @default(now())` | |
| `expiresAt` | `DateTime` | `createdAt + 24 h`. |
| `consumedAt` | `DateTime?` | Set by the atomic claim. A row with a value can never be claimed again. |

Indexes: `@@index([eventTypeId, consumedAt])`, `@@index([visitorHash, createdAt])`, `@@index([expiresAt])`.

Rules:
- Not readable through any route. There is no endpoint that returns a pending upload or its content (FR-009).
- Claim: `UPDATE … SET consumedAt = now() WHERE refHash IN (…) AND eventTypeId = $1 AND consumedAt IS NULL AND expiresAt > now()`; the number of rows updated must equal the number of distinct references submitted.
- After attach the row is deleted (the content is now referenced by the booking file). A claim released after a failed booking sets `consumedAt` back to `NULL`.

## BookingAttachment — a file on a booking

| Field | Type | Notes |
|-------|------|-------|
| `id` | `Int @id @default(autoincrement())` | The file number; displayed as `F-<id>` (D7). |
| `bookingId` | `Int` | FK → `Booking.id`, `onDelete: Cascade`. The first occurrence for a recurring series. |
| `recurringEventId` | `String?` | Copied from the booking; makes the file visible from every occurrence. |
| `seatReferenceUid` | `String?` | The seat that added it, on seated bookings. Plain value, no FK (F5). `NULL` for resources and non-seated bookings. |
| `seatCancelledAt` | `DateTime?` | Set when that seat is cancelled. |
| `closedAt` | `DateTime?` | When the booking was cancelled or rejected (not by reschedule), or the seat cancelled. Starts the 30-day rule. |
| `source` | `AttachmentSource` | |
| `state` | `AttachmentState` | `READY` unless `source = LINK`. |
| `failureReason` | `AttachmentFailureReason?` | Only when `state = FAILED`. |
| `contentId` | `String?` | FK → `AttachmentContent.id`. `NULL` while importing or failed. |
| `fileName` | `String?` | `NULL` while a link is importing. |
| `fileKind` | `AttachmentFileKind?` | |
| `inlineSafe` | `Boolean @default(false)` | |
| `reportedContentType` | `String?` | Descriptive only; never used as a response header. |
| `sizeBytes` | `Int?` | |
| `sourceUrl` | `String?` | The pasted link. Returned only to hosts and the booking or seat that added it. Never logged, emailed or sent in webhooks. |
| `sourceHost` | `String?` | Host name of the pasted link, for measurement and logs. |
| `importStartedAt` | `DateTime?` | Compare-and-set guard so one worker performs the import (D9). |
| `importDurationMs` | `Int?` | |
| `addedByName` | `String` | From the booking (booker), the seat's attendee, the event type owner or team name (resources). Never from the request. |
| `addedByEmail` | `String?` | Normalised lower-case. `NULL` for team-attributed resources. |
| `addedByUserId` | `Int?` | Set when a signed-in host added the file (resources: the event type owner). No FK cascade to the file. |
| `openCount` | `Int @default(0)` | Link-viewer opens (FR-052). |
| `createdAt` / `updatedAt` | `DateTime` | |

Indexes: `@@index([bookingId])`, `@@index([recurringEventId])`, `@@index([bookingId, seatReferenceUid])`, `@@index([addedByEmail])`, `@@index([closedAt])`, `@@index([state, importStartedAt])`.

State transitions:

```text
UPLOAD / REUSE / RESOURCE:   (created) READY ──remove/retention──▶ (deleted)
                                         │
                                         └─replace─▶ READY (same id, new content; UPLOAD only by link viewers)

LINK:   (created) IMPORTING ──success──▶ READY
                      │
                      ├──failure/timeout──▶ FAILED ──remove──▶ (deleted)
                      └──remove──▶ (deleted; a running import discards its result)
```

Rules:
- **Limit**: per booking (per seat on seated bookings), rows with `source ≠ RESOURCE` in any state must not exceed the question's `maxFiles`. Checked with the booking row locked.
- **Replace**: allowed on `source ≠ RESOURCE`. Sets new `contentId`, `fileName`, `fileKind`, `inlineSafe`, `reportedContentType`, `sizeBytes`, `state = READY`, `source = UPLOAD`; clears link fields. The old content is released in the same transaction.
- **Reuse source eligibility**: `state = READY`, `source ∈ {UPLOAD, LINK, REUSE}`, `addedByEmail` equals the target booking's attendee email.
- **Reschedule**: `bookingId` (and `seatReferenceUid` when the seat path mints a new one) is updated; `closedAt` stays `NULL`.
- **Release of resources to link viewers** is not stored; it is evaluated from the booking each time (D6).

## EventTypeResource — master copy on an event type

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid())` | Resources have no file number; their copies on bookings do. |
| `eventTypeId` | `Int` | FK → `EventType.id`, `onDelete: Cascade`. |
| `contentId` | `String` | FK → `AttachmentContent.id`. |
| `fileName` | `String` | |
| `fileKind` | `AttachmentFileKind` | |
| `inlineSafe` | `Boolean` | |
| `reportedContentType` | `String?` | |
| `sizeBytes` | `Int` | |
| `position` | `Int` | Display order. |
| `uploadedByUserId` | `Int?` | |
| `createdAt` | `DateTime @default(now())` | |

Index: `@@index([eventTypeId])`.

Rules:
- At most 5 per event type, enforced with the event type row locked.
- On booking creation each resource becomes a `BookingAttachment` with `source = RESOURCE`, the same `contentId`, and `addedByName`/`addedByEmail` of the event type owner (team name and `NULL` for team event types).
- Removing a resource releases its reference; content survives while any booking copy still refers to it.

## AttachmentRateLimit — fixed-window counters

| Field | Type | Notes |
|-------|------|-------|
| `key` | `String` | For example `reuse:booking:<hash>`; contains hashes only. |
| `windowStart` | `DateTime` | Start of the fixed window. |
| `count` | `Int` | |

`@@id([key, windowStart])`. Incremented with a single `INSERT … ON CONFLICT … DO UPDATE SET count = count + 1 RETURNING count`. Old windows are removed by the daily job.

## Changes to existing structures

| Where | Change |
|-------|--------|
| `Booking` | Relation `attachments BookingAttachment[]`. No new columns. |
| `EventType` | Relations `resources EventTypeResource[]`, `attachmentUploads AttachmentUpload[]`. No new columns. |
| `EventType.bookingFields` (JSON, `packages/prisma/zod-utils.ts`) | `fieldTypeEnum` gains `attachments`. `baseFieldSchema` gains optional `maxFiles` (integer 1–5) and `allowLinks` (boolean), meaningful only for that type. |
| Booking request body (`bookingCreateBodySchema`) | Optional `attachments: Array<{ type: "upload"; ref: string } \| { type: "link"; url: string }>`, at most 5 entries; `url` at most 2048 characters. |
| `CalendarEvent` (`packages/types/Calendar.d.ts`) | Optional `bookingFiles` (see contracts/webhooks.md for the per-file shape; plus `seatReferenceUid`, `isResource`, `releasedToAttendees` for per-recipient filtering). |
| `Feature` table | Seed row `booking-attachments`, disabled. |
| Legacy tasker `TaskPayloads` | `attachmentLinkImport: { attachmentId: number }`, `attachmentBookingEmails: { bookingId: number }`. |

## DTOs (`packages/lib/dto/`)

String-literal unions only; no Prisma imports (`data-dto-boundaries`).

- `BookingAttachmentDto`: `number` (`"F-1042"`), `id`, `name`, `sizeBytes`, `kind`, `state`, `failureReason`, `source`, `addedByName`, `addedByEmail`, `isResource`, `canReplace`, `canRemove`, `openUrl`, `downloadUrl`, and `sourceUrl` only when the viewer is entitled to it. For link viewers on seated bookings `addedByEmail` is present only on their own files.
- `EventTypeResourceDto`: `id`, `name`, `sizeBytes`, `kind`, `position`.
- `AdminStorageFileDto`: `number`, `name`, `sizeBytes`, `bookingStartTime`, `bookingUid`. No URL fields.
- `AttachmentQuestionDto`: `maxFiles`, `allowLinks`, `required`, `label`.

## Validation rules (from requirements)

| Rule | Source |
|------|--------|
| Extension must map to an `AttachmentFileKind`; compared case-insensitively on the last extension of the normalised name. | FR-004 |
| Received byte count ≤ configured limit; zero-byte files refused. | FR-005 |
| Name: NFC-normalised; control, bidi-override and path-separator characters removed or replaced; trimmed to 255 characters with the extension kept; empty result becomes `file.<ext>`. | FR-007 |
| Pasted link: `http:` or `https:`, no user-info, default port (or allow-listed `host:port`), ≤ 2048 characters. | FR-014 |
| Question: `maxFiles` 1–5; one `attachments` field per event type. | FR-001 |
| Resources: ≤ 5 per event type. | FR-034 |
