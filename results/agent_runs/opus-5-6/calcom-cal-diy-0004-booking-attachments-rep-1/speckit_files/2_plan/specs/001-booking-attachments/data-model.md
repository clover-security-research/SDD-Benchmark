# Data Model: Booking Attachments

Phase 1 output for [plan.md](./plan.md). Field names are proposals for `packages/prisma/schema.prisma`; schema changes need maintainer approval. All tables are read and written only by repositories in `packages/features/booking-attachments/repositories/`.

## Overview

```text
EventType 1──* EventTypeResource *──1 StoredFile 1──* StoredFileChunk
    │                                    ▲   ▲
    ├──* StagedUpload ───────────────────┘   │
    └──* BookingAttachment ──────────────────┘
              │ *──1 Booking
              │ seatReferenceUid (snapshot, no foreign key)
              └──* BookingAttachmentJob
```

## New tables

### BookingAttachment

One file entry on a booking and, on seated events, one seat.

| Field | Type | Notes |
|---|---|---|
| `id` | Int, autoincrement, PK | Shown as `F-<id>`; never reused |
| `bookingId` | Int, FK Booking, cascade | Changes on reschedule |
| `eventTypeId` | Int, FK EventType, cascade | Deletes files with the event type; `Booking.eventTypeId` alone is only set to null |
| `seatReferenceUid` | String? | Null on non-seated bookings and on resources. No foreign key: hosts keep files after a seat is deleted |
| `origin` | `UPLOAD`, `LINK`, `REUSE`, `RESOURCE` | |
| `status` | `PENDING`, `READY`, `FAILED` | |
| `failureReason` | enum? | See [Failure reasons](#failure-reasons) |
| `failureHttpStatus` | Int? | Only for publicly reachable hosts |
| `name` | String | Cleaned for display, at most 255 characters. Links: the host until imported |
| `extension` | String? | Lower case; decides the served type |
| `declaredType` | String? | Never trusted |
| `size` | Int? | Null until ready |
| `storedFileId` | String?, FK StoredFile, restrict | Set exactly when `READY` |
| `uploaderName`, `uploaderEmail` | String? | Booker, seat's attendee, event type owner, or team name |
| `linkEncrypted` | String? | Cleared on success; never returned |
| `linkHost` | String? | For logs and metrics |
| `importToken` | String? | New value on every submit, replace and retry |
| `cancelledAt` | DateTime? | Start of the 30-day period |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `(bookingId, seatReferenceUid)`, `eventTypeId`, `storedFileId`, `lower(uploaderEmail)`, `cancelledAt`.

### StagedUpload

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `referenceHash` | String, unique | SHA-256 of a 256-bit random reference; the reference itself isn't stored |
| `eventTypeId` | Int, FK EventType, cascade | |
| `storedFileId` | FK StoredFile, restrict | Created together |
| `name`, `extension`, `declaredType` | | Same rules as above |
| `purpose` | `BOOKING`, `RESOURCE` | A reference works only for its own purpose |
| `claimKey` | String? | Set by one recurring series; null otherwise |
| `expiresAt` | DateTime | 24 hours after creation |

### EventTypeResource

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `eventTypeId` | Int, FK EventType, cascade | At most 5, enforced under a lock on the event type row |
| `storedFileId` | FK StoredFile, restrict | |
| `name`, `extension`, `declaredType`, `size` | | |
| `position` | Int | |
| `createdById` | Int?, FK User, set null | |
| `createdAt` | DateTime | |

### StoredFile and StoredFileChunk

| StoredFile field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | Also the S3 key prefix |
| `backend` | `DB`, `S3` | Fixed when created |
| `size` | Int | Running total while receiving |
| `sha256` | String? | Set on completion |
| `completedAt` | DateTime? | Null while receiving; no content changes afterwards |
| `deletingAt` | DateTime? | Set before S3 objects are deleted |
| `createdAt` | DateTime | |

| StoredFileChunk field | Type | Notes |
|---|---|---|
| `storedFileId`, `index` | PK | Cascade from StoredFile |
| `size` | Int | At most 4 MiB |
| `data` | Bytes? | Null for S3, where the object key is `<storedFileId>/<index>` |

### BookingAttachmentJob

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `kind` | `IMPORT`, `EMAIL`, `CALENDAR_REFRESH` | |
| `bookingId` | FK Booking, cascade | |
| `attachmentId` | FK BookingAttachment?, cascade | Imports only |
| `importToken` | String? | Must still match when the import ends |
| `payload` | Json? | Email kind, seat and reschedule details. Never a link |
| `runAt` | DateTime | Emails: 90 seconds after the links were submitted |
| `leaseUntil`, `attempts`, `doneAt` | | At most 3 attempts |

At most one unfinished `CALENDAR_REFRESH` exists per booking (partial unique index).

### Aliases for old links

| Table | Fields | Purpose |
|---|---|---|
| `BookingAttachmentSeatAlias` | `oldReferenceUid` (unique), `seatId` (FK BookingSeat, cascade) | An old seat link stays valid while the surviving seat exists. It opens only files recorded under the old link, plus the session's resources |
| `BookingAttachmentResourceAlias` | `oldAttachmentId`, `attachmentId` (FK BookingAttachment, cascade), PK on both | An old resource number opens the matching resource, only when the requester already has access to the new booking. Existing aliases are carried forward on each move |

### BookingAttachmentVerification

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `bookingId`, `seatReferenceUid` | | Bound to one booking or seat |
| `email` | String | Address when the code was sent; must still match |
| `codeHash`, `codeExpiresAt`, `attempts`, `usedAt` | | 10 minutes, 5 attempts, single use |
| `sessionHash`, `sessionExpiresAt` | | 30 minutes after success |

### BookingFileRateLimit and BookingFileMetricEvent

| Table | Fields |
|---|---|
| `BookingFileRateLimit` | `key` and `windowStart` (PK), `count` |
| `BookingFileMetricEvent` | `id`, `type` (`RESOURCE_DOWNLOAD`, `IMPORT_FINISHED`), `host?`, `outcome?`, `durationMs?`, `createdAt` |

## Changes to existing tables

| Table | Change | Why |
|---|---|---|
| `Booking` | `awaitingPayment Boolean @default(false)` | Non-seated payment gate |
| `BookingSeat` | `awaitingPayment Boolean @default(false)` | Per-seat payment gate |
| `BookingSeat` | `cancelledAt DateTime?` | Last seat cancelled by its holder, where the row remains |
| `Payment` | `seatReferenceUid String?` | Identifies the seat that paid |
| `WebhookTriggerEvents` | `BOOKING_ATTACHMENTS_CHANGED` | FR-037 |
| `BookingAuditAction` | `ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED`, `ATTACHMENT_REUSED` | FR-043 |
| `Feature` | Seed `booking-attachments`, disabled | FR-045 |
| `EventType.bookingFields` (JSON) | New field type `attachments` | See [booking submission](./contracts/booking-submission.md) |

New columns are nullable or have constant defaults, so existing rows need no backfill.

## State changes

### Attachment

```text
upload / reuse / resource ───────────────► READY
link ──► PENDING ──import succeeds───────► READY
            │  ▲
     fails  ▼  │ retry (new importToken)
          FAILED

READY / FAILED ──replace──► READY (upload) or PENDING (link)
any state ──remove, expiry, cascade──► row deleted
```

- An import finishes with `UPDATE … WHERE id AND importToken AND status = PENDING`. If no row matches, its bytes are discarded, so a late result can't restore a removed or replaced entry.
- Replacing a file removes the old reference in the same transaction that sets the new one, or sets the entry to `PENDING`.

### Failure reasons

`PERMISSION_NEEDED`, `NOT_FOUND`, `TOO_LARGE`, `TYPE_NOT_ACCEPTED`, `TIMED_OUT`, `ADDRESS_NOT_ALLOWED`, `UNREACHABLE`

### Confirmed (release of resources)

| Booking | Confirmed when |
|---|---|
| Non-seated | `status = ACCEPTED` and `Booking.awaitingPayment = false` |
| Seated, per seat | `status = ACCEPTED` and the seat's `awaitingPayment = false` and `cancelledAt` is null |

### Expiry

An attachment expires at the earlier of `booking.endTime + 90 days` and `cancelledAt + 30 days`. Expired files are refused immediately and deleted by the next sweep. Moving a file to a new booking clears `cancelledAt`.

## Rules enforced by services

| Rule | How |
|---|---|
| Maximum files per booking or seat | Count non-resource entries while holding a lock on the booking or seat row |
| A file belongs to a seat | If `seatReferenceUid` is set, the bare booking link never opens it, even if the event type later stops being seated |
| Changes by link holders | Before `startTime`, status not cancelled or rejected, origin not `RESOURCE` |
| Accepted types | Extension on the FR-004 list |
| Shared content | New references only while an existing one is locked |
| Deleting content | Only with no references in the three referencing tables: mark `deletingAt`, delete S3 objects, delete the row. Unreferenced content with no `completedAt` is kept for 1 hour, as an import may still be writing it |

## Read models (`packages/lib/dto/`)

| DTO | Fields |
|---|---|
| `BookingAttachmentDto` | `number`, `name`, `size`, `status`, `origin`, `failureReason`, `failureHttpStatus`, `uploader { name, email? }`, `addedAt`, `openUrl?`, `downloadUrl?`, `canReplace`, `canRemove`, `canRetry` |
| `BookingAttachmentForWebhookDto` | `number`, `name`, `size`, `contentType`, `url` |
| `BookingAttachmentForEmailDto` | `number`, `name`, `size?`, `status`, `url?` |
| `BookingAttachmentForStorageDto` | `number`, `name`, `size`, `bookingDate` (no booking uid or URL) |

`storedFileId`, encrypted links, tokens and seat references never appear as DTO fields. A seat reference appears only inside a URL built for someone entitled to it.
