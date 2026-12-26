# Data Model: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Reasons**: [research.md](./research.md)

All tables are new. No existing column is changed; `Booking`, `EventType` and `User` gain relation fields only. Types are Prisma types.

```text
EventType 1──* EventTypeResource *──1 StoredFile 1──* StoredFileChunk (database driver)
EventType 1──* StagedUpload      *──1 StoredFile
Booking   1──* BookingAttachment *──1 StoredFile
Booking   1──* BookingFileLinkAlias
Booking   1──* BookingFileImportJob 1──* BookingAttachment
Booking   1──* BookingFileReuseChallenge
BookingAttachment 1──1 BookingFileNumber (by value)
```

## StoredFile

The exact bytes behind one or more entries. Never modified after `complete`.

| Field | Type | Notes |
|---|---|---|
| `id` | String (uuid) | Also the S3 object key suffix. Never exposed |
| `driver` | `DATABASE` \| `S3` | Recorded per blob, so changing the setting does not strand files |
| `size` | Int | Bytes counted on receipt |
| `sha256` | String | For integrity tests; not used to deduplicate |
| `complete` | Boolean | False while streaming |
| `createdAt` | DateTime | Incomplete blobs are swept after 1 hour |

`StoredFileChunk`: `storedFileId` (cascade), `index`, `data Bytes` (up to 1 MB); primary key `(storedFileId, index)`.

A blob is deleted when complete and referenced by no attachment, staged upload or resource. The S3 object is deleted before the row, so a failure is retried.

## BookingFileNumber

`id Int @id @default(autoincrement())`. A row is inserted for each number issued and never deleted.

## BookingAttachment

| Field | Type | Notes |
|---|---|---|
| `id` | String (uuid) | Internal; used for entries with no number |
| `number` | Int? unique | Set when contents are first stored; never changes |
| `bookingId` | Int | FK, cascade |
| `seatReferenceUid` | String? | Plain string. Set on every seated booking entry |
| `origin` | `UPLOAD` \| `LINK` \| `REUSE` \| `RESOURCE` | |
| `state` | `READY` \| `FETCHING` \| `FAILED` | |
| `name` | String | Sanitised for display, at most 255 characters |
| `extension` | String | From the accepted list; empty until fetched |
| `size` | Int? | |
| `storedFileId` | String? | FK, restrict. Required when `READY` |
| `addedByName`, `addedByEmail` | String, String? | Snapshot. Email empty for team resources and when the host hides theirs |
| `sourceUrlEncrypted` | String? | Links only; cleared on success |
| `importJobId`, `importAttempt` | String?, Int | A result is applied only if the attempt still matches |
| `failureCode`, `failureHttpStatus` | enum?, Int? | See below |
| `claimedTokenHash` | String?, indexed | Hash of the upload reference it was claimed with, to recognise a repeated submission. Empty on recurring copies |
| `sourceResourceId` | String? | Plain string; groups per-seat copies of a resource |
| `paymentDue` | Boolean | Resources: payment was due from this attendee at booking |
| `paymentId` | Int? | Resources: the payment that releases it |
| `releasedAt` | DateTime? | Resources only; once set, stays |
| `terminalAt` | DateTime? | When cleanup first saw the booking or seat cancelled or rejected |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `(bookingId, seatReferenceUid)`, `(storedFileId)`, `(terminalAt)`, `(importJobId)`.

**Failure codes**: `NOT_ALLOWED` (refused address, one generic message), `HTTP_ERROR`, `NOT_A_FILE`, `TYPE_NOT_ACCEPTED`, `TOO_LARGE`, `TIMED_OUT`, `UNREACHABLE`, `RATE_LIMITED`.

### States

```text
upload / reuse / resource ───────────────► READY ──replace──► READY (same number, new blob)
link ──► FETCHING ──stored──► READY
            │  ▲
          fails  try again (before start, links still allowed)
            ▼  │
          FAILED ──replace with upload──► READY (number issued now)

any state ──remove / retention / admin──► row deleted
```

A finished import is applied only if the entry is still `FETCHING` with the same attempt and the booking is active; otherwise its blob is discarded.

### Rules

- **Limit** (FR-003, FR-024): entries with origin other than `RESOURCE`, in any state, counted per booking or per seat. Counted and inserted under a row lock on the booking or seat.
- **Add**: flag on, booking active, before start, question present and visible, count below the current limit.
- **Replace**: as above but without the question or limit test. Upload only.
- **Remove by attendee**: flag on, booking active, before start, not a resource. **By host**: any time while the flag is on.
- **Attribution**: from the booking's booker or the seat's attendee (FR-021).
- **Visibility of a resource** to anyone but a host: only when `releasedAt` is set. Hosts see unreleased ones marked "not delivered yet".
- **Grouping**: hosts and administrators see rows sharing `(bookingId, sourceResourceId)` as one, under the lowest number; removing it deletes all of them.

### Release rule

`releasedAt` is set when all hold:

1. booking status is `ACCEPTED`; and
2. `paymentDue` is false, **or** the payment in `paymentId` succeeded and is not refunded, **or** that payment is a card hold whose setup intent succeeded.

If `paymentDue` is true and `paymentId` is empty, the resource stays withheld.

## StagedUpload

| Field | Type | Notes |
|---|---|---|
| `id` | String (uuid) | |
| `tokenHash` | String unique | SHA-256 of the reference held by the browser |
| `eventTypeId` | Int | FK, cascade |
| `storedFileId` | String | FK, restrict |
| `name`, `extension`, `size` | | As validated on upload |
| `expiresAt` | DateTime, indexed | 24 hours after creation |

Claiming deletes the row and inserts a `BookingAttachment` in one transaction. A claim also requires `expiresAt` in the future and a matching `eventTypeId`.

## EventTypeResource

`id` (uuid), `eventTypeId` (FK, cascade), `storedFileId` (FK, restrict), `name`, `extension`, `size`, `addedByUserId` (FK, set null), `createdAt`. At most 5 per event type, checked under a row lock. Managed children read the parent's.

## BookingFileLinkAlias

`oldKey` (String, primary key: a booking UID or seat reference), `bookingId` (FK, cascade), `seatReferenceUid` (String?). Written in the reschedule transaction. Aliases pointing at the old booking are repointed, so lookup is a single step.

## BookingFileImportJob

`id` (uuid), `bookingId` (FK, cascade), `seatReferenceUid`, `emailAction` (`NONE` \| `REQUEST` \| `CONFIRM` \| `RESCHEDULE` \| `SEAT`), `emailDueAt` (90 s after booking), `emailsClaimedAt`, `leaseUntil`, `finishedAt`, `createdAt`. "Try again" and links added later use `NONE`. A recurring series has one job, on its first booking, shared by the entries of every occurrence.

## BookingFileReuseChallenge

`id` (uuid), `bookingId` (FK, cascade), `seatReferenceUid`, `email` (lower case), `codeHash`, `codeExpiresAt`, `codeAttempts`, `consumedAt`, `tokenHash` (unique, set when the code is accepted), `tokenExpiresAt`, `numberAttempts`. Deleted a day after expiry.

## BookingFileRateLimit

`key` (hash of action and subject), `windowStart`, `count` (BigInt; requests or bytes); primary key `(key, windowStart)`. Updated by a single atomic upsert.

## BookingFileMetric

`day` (Date), `name`, `dimension` (default empty), `count` (BigInt), `totalMs` (BigInt); primary key `(day, name, dimension)`. Names: `upload_staged`, `upload_claimed`, `booking_with_files`, `resource_download`, `import_success`, `import_failure`. `dimension` is the domain for imports. Event types in use are counted by query.

## Changes to existing definitions

| Definition | Change |
|---|---|
| `WebhookTriggerEvents` | Add `BOOKING_ATTACHMENTS_CHANGED` |
| `BookingAuditAction` | Add `ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED`, `ATTACHMENT_REUSED` |
| `fieldTypeEnum` (`packages/prisma/zod-utils.ts`) | Add `attachments` |
| `fieldSchema` | Add optional `maxFiles` (1–5) and `allowLinks` |
| `Feature` rows | Seed `booking-attachments`, disabled |

## Accepted types

| Extension | Content type sent | Open |
|---|---|---|
| pdf | `application/pdf` | In browser |
| png, jpg/jpeg, gif, webp | `image/png`, `image/jpeg`, `image/gif`, `image/webp` | In browser |
| txt | `text/plain; charset=utf-8` | In browser |
| svg | `image/svg+xml` | Inert picture page |
| csv | `text/csv; charset=utf-8` | Downloads |
| heic | `image/heic` | Downloads |
| doc, xls, ppt | `application/msword`, `application/vnd.ms-excel`, `application/vnd.ms-powerpoint` | Downloads |
| docx, xlsx, pptx | The matching `application/vnd.openxmlformats-officedocument.*` type | Downloads |
| zip | `application/zip` | Downloads |

## Retention

| Record | Deleted |
|---|---|
| Attachment on an active or past booking | 90 days after the booking's end time |
| Attachment on a cancelled or rejected booking, or cancelled seat | 30 days after `terminalAt`, or the rule above if sooner |
| Staged upload | At `expiresAt` |
| Resource | When the host removes it or the event type is deleted |
| Blob | At the next hourly run after its last reference goes |

A seat counts as cancelled when its reference matches neither a `BookingSeat` nor an alias.
