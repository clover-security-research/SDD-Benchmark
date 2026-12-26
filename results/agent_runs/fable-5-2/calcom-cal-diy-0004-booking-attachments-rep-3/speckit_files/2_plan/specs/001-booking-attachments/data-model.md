# Data Model: Booking Attachments

**Feature**: `001-booking-attachments` | **Date**: 2026-12-25 | **Research**: [research.md](./research.md)

All models are added to `packages/prisma/schema.prisma` with a migration. Field types are given in Prisma terms. Existing models gain back-relations only (`Booking`, `EventType`); no existing column changes.

## Overview

```text
EventType 1 ──< EventTypeResource >── 1 AttachmentBlob 1 ── 0..1 AttachmentBlobData
                                          ▲      ▲
Booking   1 ──< BookingAttachment  >──────┘      │
                                                 │
EventType 1 ──< PendingUpload      >─────────────┘

AttachmentReuseChallenge   (standalone)
booking_attachment_number_seq  (Postgres sequence shared by BookingAttachment and EventTypeResource)
```

## AttachmentBlob

Immutable description of stored bytes. Never exposed outside the server.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `size` | `Int` | bytes; > 0 and ≤ configured limit |
| `sha256` | `String` | hex; computed at write |
| `backend` | `AttachmentStorageBackend` | `DATABASE` \| `S3`; the backend this blob was written to, so changing the setting does not strand old files |
| `storageKey` | `String?` | object key when `S3` |
| `createdAt` | `DateTime @default(now())` | |

Deleted when no `BookingAttachment`, `EventTypeResource` or `PendingUpload` references it (eagerly on explicit remove/replace, otherwise by the orphan sweep). References use `onDelete: Restrict` from the blob's side.

## AttachmentBlobData

| Field | Type | Notes |
|---|---|---|
| `blobId` | `String @id` | FK → `AttachmentBlob`, `onDelete: Cascade` |
| `data` | `Bytes` | exact bytes as received |

Only the database storage adapter reads or writes this table.

## PendingUpload

A file uploaded (or granted for reuse) before a booking exists.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `referenceHash` | `String @unique` | SHA-256 of the 256-bit reference returned to the client; the reference itself is not stored |
| `eventTypeId` | `Int` | FK → `EventType`, `onDelete: Cascade` |
| `fieldName` | `String` | the Attachments question it was uploaded for |
| `blobId` | `String` | FK → `AttachmentBlob` |
| `fileName` | `String` | already sanitised |
| `extension` | `String` | accepted, lower-case |
| `declaredContentType` | `String?` | informational |
| `source` | `BookingAttachmentSource` | `UPLOAD` or `REUSE` |
| `boundEmail` | `String?` | set for `REUSE`: the verified email the claim must match |
| `sourceIpHash` | `String` | salted hash; for quotas |
| `expiresAt` | `DateTime` | created + 24 h |
| `claimedAt` | `DateTime?` | |
| `claimedRecurringEventId` | `String?` | lets further occurrences of the same series claim it |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `[sourceIpHash, createdAt]`, `[expiresAt]`.

**Claim rule** (single conditional update inside the booking transaction): matches when the hash matches, `expiresAt > now`, `eventTypeId` and `fieldName` match, `boundEmail` is null or equals the attendee's email, and either `claimedAt` is null or `claimedRecurringEventId` equals the booking's non-null `recurringEventId`.

**States**: unclaimed → claimed. Claimed and unclaimed rows alike are deleted by the daily job once `expiresAt` has passed; the blob is deleted then if nothing else references it.

## BookingAttachment

One file on one booking.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | internal |
| `number` | `Int @unique @default(dbgenerated("nextval('booking_attachment_number_seq')"))` | shown as `F-<n>`; kept on replace; never reused |
| `bookingId` | `Int` | FK → `Booking`, `onDelete: Cascade`; updated when the booking is rescheduled |
| `seatReferenceUid` | `String?` | plain string, no FK; set for attendee-added files on seated bookings; null for resources |
| `seatCancelledAt` | `DateTime?` | set when that seat is cancelled |
| `fieldName` | `String?` | the question it counts against; null for resources |
| `source` | `BookingAttachmentSource` | `UPLOAD` \| `LINK` \| `REUSE` \| `RESOURCE` |
| `state` | `BookingAttachmentState` | `READY` \| `FETCHING` \| `FETCH_FAILED` |
| `failureReason` | `BookingAttachmentFailureReason?` | set only when `FETCH_FAILED` |
| `blobId` | `String?` | FK → `AttachmentBlob`; null until `READY` |
| `fileName` | `String?` | sanitised; null until a link import knows it |
| `extension` | `String?` | accepted, lower-case; decides how the file is served |
| `size` | `Int?` | denormalised from the blob for lists |
| `declaredContentType` | `String?` | informational; passed to webhooks; never used to serve |
| `sourceUrl` | `String?` | link entries only, while `FETCHING`/`FETCH_FAILED`; cleared on success; never returned by any API |
| `sourceHost` | `String?` | link entries; for logs and adoption measures |
| `importDurationMs` | `Int?` | link entries |
| `uploaderName` | `String` | attendee name from the form, or the event type owner's name for resources |
| `uploaderEmail` | `String` | lower-cased; same origin as above |
| `openCount` | `Int @default(0)` | incremented for resource copies only |
| `deleteAfter` | `DateTime` | retention date; see research R12 |
| `createdAt` / `updatedAt` | `DateTime` | |

Indexes: `[bookingId]`, `[bookingId, seatReferenceUid]`, `[deleteAfter]`, `[uploaderEmail]`, `[state, updatedAt]`.

**Validation rules**

- Per question, per booking (per `seatReferenceUid` on seated bookings): count of rows with source `UPLOAD`/`LINK`/`REUSE` in any state ≤ the question's maximum (1–5). Checked inside the transaction that adds a row.
- `READY` ⇒ `blobId`, `fileName`, `extension`, `size` are set. `FETCH_FAILED` ⇒ `failureReason` set and `blobId` null.
- `RESOURCE` rows have `seatReferenceUid` and `fieldName` null and cannot be replaced or removed through a booking or seat link.
- An attendee-added row on a seated booking always has `seatReferenceUid`.

**State transitions**

```text
(upload / reuse / resource copy) ─────────────────────────► READY
(link submitted) ─► FETCHING ─► READY            (blob stored, sourceUrl cleared)
                        └────► FETCH_FAILED ─► FETCHING   (attendee retries, before start)
READY ─► READY                                   (replace: new blob, same number)
any  ─► deleted                                  (remove, retention, booking deleted)
```

Every transition except resource copy and deletion-by-retention emits `BOOKING_ATTACHMENTS_CHANGED`; add / replace / remove / reuse write a booking audit entry.

## EventTypeResource

A file the owner attaches to an event type (at most 5 per event type).

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | |
| `number` | `Int @unique`, same sequence default | |
| `eventTypeId` | `Int` | FK → `EventType`, `onDelete: Cascade` |
| `blobId` | `String` | FK → `AttachmentBlob` |
| `fileName`, `extension`, `size`, `declaredContentType` | as above | |
| `addedByUserId` | `Int?` | FK → `User`, `onDelete: SetNull` |
| `createdAt` | `DateTime @default(now())` | |

Index: `[eventTypeId]`. Limit of 5 checked in the transaction that inserts. Only the event type's owner may add or remove (see contracts). Copied onto a booking as `BookingAttachment` rows with source `RESOURCE` when the booking is created; the copy is unaffected by later changes to the resource.

## AttachmentReuseChallenge

Proof of control of an email address for reuse.

| Field | Type | Notes |
|---|---|---|
| `id` | `String @id @default(uuid())` | returned to the client as the challenge id |
| `emailHash` | `String` | hash of the lower-cased email |
| `codeHash` | `String` | hash of the 6-digit code |
| `sourceIpHash` | `String` | |
| `attempts` | `Int @default(0)` | locked at 5 |
| `expiresAt` | `DateTime` | created + 10 min |
| `consumedAt` | `DateTime?` | single use |
| `createdAt` | `DateTime @default(now())` | |

Indexes: `[emailHash, createdAt]`, `[sourceIpHash, createdAt]`, `[expiresAt]`. Request and attempt limits are counted from these rows.

## Enums

- `AttachmentStorageBackend`: `DATABASE`, `S3`
- `BookingAttachmentSource`: `UPLOAD`, `LINK`, `REUSE`, `RESOURCE`
- `BookingAttachmentState`: `READY`, `FETCHING`, `FETCH_FAILED`
- `BookingAttachmentFailureReason`: `NEEDS_PERMISSION`, `NOT_FOUND`, `TOO_LARGE`, `NOT_ACCEPTED_TYPE`, `TIMED_OUT`, `LINK_NOT_ALLOWED`, `UNAVAILABLE`

## Changes to existing enums and data

| Item | Change |
|---|---|
| `WebhookTriggerEvents` | add `BOOKING_ATTACHMENTS_CHANGED` |
| `BookingAuditAction` | add `FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED`, `FILE_REUSED` |
| `Feature` table | seed `booking-attachments` (disabled); a GA migration enables it |
| Booking-form field schema (JSON in `EventType.bookingFields`) | new field type `attachments` with options `maxFiles` (1–5, default 3) and `allowLinks` (default true); additive, no data migration |
| `Booking.responses` | the Attachments question's value is not persisted (research R13) |

## Application-layer DTOs (`packages/lib/dto/`)

- `BookingAttachmentDto`: `number`, `fileName`, `size`, `source`, `state`, `failureReason`, `uploaderName`, `uploaderEmail`, `createdAt`, `canChange`. No ids, no `sourceUrl`, no blob fields, no `bookingId`.
- `BookingAttachmentForSeatDto`: the same shape; produced only by the access service's seat projection.
- `EventTypeResourceDto`: `number`, `fileName`, `size`, `createdAt`.
- `AttachmentStorageUsageDto`: `totalBytes`, `instanceTotalBytes`, `files: { number, fileName, size, bookingStartTime }[]`. No booking `uid`.
- `BookingAttachmentWebhookDto`: `number`, `name`, `size`, `contentType`, `url`.

Enum values cross the boundary as string-literal unions, per the repository's DTO rule.
