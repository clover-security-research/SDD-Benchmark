# Data Model: Booking Attachments

**Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All tables are new except where noted, and live in `packages/prisma/schema.prisma`. Adding them needs maintainer approval under the repository's "Ask first" rule.

## Relationships

```text
EventType 1─* EventTypeResource *─1 BookingFileBlob
EventType 1─* StagedBookingFile *─1 BookingFileBlob
Booking   1─* BookingAttachment *─0..1 BookingFileBlob 1─* BookingFileChunk
Booking   1─0..1 BookingResourceDelivery
Booking   1─* BookingFileEmailHold
Booking   1─* BookingFileReuseVerification
BookingSeat ··· BookingAttachment.seatReferenceUid   (value, not a foreign key)
```

Rows owned by a booking or event type cascade when it is deleted. References to `BookingFileBlob` are `Restrict`.

## BookingFileBlob

The stored contents. Immutable once complete.

| Field | Type | Rules |
|---|---|---|
| id | uuid | Primary key |
| storage | enum `DB`, `S3` | Set from the operator setting at write time; reads use this value, so changing the setting keeps old files readable |
| storageKey | string? | Random S3 key, never derived from user data |
| size | int | Actual bytes received |
| completedAt | datetime? | Null while writing; incomplete blobs cannot be referenced |
| purgingAt | datetime? | Set when deletion starts; blocks new references |
| createdAt | datetime | |

`BookingFileChunk`: `(blobId, index)` primary key, `data` bytes up to 1 MiB, cascades with the blob. Used only for `DB`.

**Lifecycle**: writing → complete → purging → gone. Incomplete blobs older than 24 hours are purged.

## BookingAttachment

| Field | Type | Rules |
|---|---|---|
| id | int, autoincrement | **The file number**: `F-<id>`. One sequence for the instance; gaps are normal |
| bookingId | int | FK, cascade; changes on reschedule |
| isSeated | boolean | Set at creation; once true the shared booking uid never grants access |
| seatReferenceUid | string? | Required for attendee files on seated bookings; null for resources |
| origin | enum `UPLOAD`, `LINK`, `REUSE`, `RESOURCE` | |
| state | enum `IMPORTING`, `READY`, `FAILED` | |
| name | string | Original name, made safe for display, up to 255 characters |
| size | int? | Null until ready |
| contentType | string? | As declared; untrusted |
| blobId | uuid? | Required when `READY`, null otherwise |
| uploaderName, uploaderEmail | string | For resources, host name only is shown |
| uploaderEmailNormalized | string? | Lower case; used for reuse; null for resources |
| sourceResourceId | int? | Resources only. Snapshot, not a foreign key |
| sourceUrlEncrypted | string? | Links only. Cleared on success or replacement |
| failureReason | enum? | See below |
| failureStatusCode | int? | Remote HTTP status, when there was one |
| importLeaseToken, importLeaseUntil | string?, datetime? | Prevent double processing |
| formerAccessUids | string[] | Earlier booking or seat uids that keep **read** access |
| cancelledAt | datetime? | Starts the 30-day clock |
| createdAt, updatedAt | datetime | |

**Failure reasons**: `PERMISSION_REQUIRED`, `NOT_FOUND`, `TOO_LARGE`, `TIMED_OUT`, `ADDRESS_NOT_ALLOWED`, `UNSUPPORTED_TYPE`, `NOT_A_FILE`, `TOO_MANY_REDIRECTS`, `UNREACHABLE`, `REMOTE_ERROR`.

**Constraints and indexes**: unique `(bookingId, sourceResourceId)`; indexes on `(bookingId, seatReferenceUid)`, `blobId`, `cancelledAt` and `(state, importLeaseUntil)`.

**Transitions**

| From | Event | To |
|---|---|---|
| — | Staged upload claimed, reuse, resource delivered | `READY` |
| — | Link submitted | `IMPORTING` |
| `IMPORTING` | Import succeeds, row present and lease held | `READY` |
| `IMPORTING` | Import fails | `FAILED` |
| `FAILED` | Retry, or replace with a link, before start | `IMPORTING` |
| `READY`, `FAILED`, `IMPORTING` | Replace with a file, before start | `READY`, same id, new blob; any running import loses its lease |
| any | Removed, retention, administrator deletion | row deleted, blob purged if unreferenced |

**Rules enforced under a lock on the `Booking` row**

- Attendee files (all origins except `RESOURCE`, all states) stay within the question's current maximum, per booking or per seat.
- Before the start time, status not cancelled or rejected, and an Attachments question present: required for attendee adds, reuse and link retries.
- Replace and remove need the first two conditions, not the question, and never apply to resources.
- Hosts may remove any file at any time.

## StagedBookingFile

| Field | Type | Rules |
|---|---|---|
| id | int | Internal only |
| tokenHash | string, unique | SHA-256 of the 32-byte identifier returned to the browser |
| eventTypeId | int | FK, cascade; must match at claim |
| name, contentType, size, blobId | | As above |
| claimKey | string? | Server-generated, for a recurring series only |
| expiresAt | datetime, indexed | Creation + 24 hours |

**Claim**: hash matches, event type matches, not expired, and unclaimed or claimed by this series. A single claim deletes the row in the same transaction. A rollback leaves it usable.

## EventTypeResource

| Field | Type | Rules |
|---|---|---|
| id | int | |
| eventTypeId | int | FK, cascade; at most 5, checked under a lock on the event type |
| name, contentType, size, blobId | | Same type and size rules |
| uploadedByUserId | int? | Set null when the user is deleted |
| createdAt | datetime | Display order |

Not selected by any public event query. Duplicating an event type copies its resources, sharing blobs. Managed child event types read the parent's.

## BookingResourceDelivery

| Field | Type | Rules |
|---|---|---|
| bookingId | int | Primary key, cascade |
| deliveredAt | datetime | The insert that wins performs the copy, in one transaction |
| unlockedAt | datetime? | Non-seated bookings: resources visible to attendees only when set |

## BookingSeat (existing, two new fields)

| Field | Type | Rules |
|---|---|---|
| paymentId | int?, unique | The payment for this seat, linked when it is created |
| resourcesUnlockedAt | datetime? | Resources visible to this seat only when set |

Both carry over when rescheduling recreates the seat. Existing seats start with null values and see no resources.

## BookingFileReuseVerification

| Field | Type | Rules |
|---|---|---|
| id | uuid | |
| bookingId, seatReferenceUid | int, string? | Code works only for this booking or seat |
| emailNormalized | string | From the booking or seat, never from the request |
| codeHash | string | Keyed hash |
| attempts | int | Refused after 5 |
| codeExpiresAt | datetime | Sent + 10 minutes |
| sessionTokenHash, sessionExpiresAt | string?, datetime? | Set on success; verified + 30 minutes. Clears `codeHash` |

Sending a new code invalidates earlier unused codes for that booking or seat.

## BookingFileEmailHold

| Field | Type | Rules |
|---|---|---|
| id | uuid | |
| bookingId, seatReferenceUid | int, string? | |
| kind | enum `REQUESTED`, `CONFIRMED`, `RESCHEDULED` | A later kind replaces an unreleased one |
| dueAt | datetime | Creation + 90 seconds |
| releasedAt | datetime? | Set by a conditional update; the caller that sets it sends |

At most one unreleased hold per booking and seat.

## BookingFileRateLimit

`key` (hashed, primary key), `hits` (datetime[]), `updatedAt`. Entries outside the window are pruned on use; idle rows are removed daily.

| Purpose | Key | Limit |
|---|---|---|
| Staged upload | client address | 60 files per hour |
| Adding to a booking | client address | Shares the 60 per hour |
| Link retry | booking | 10 per hour |
| Code sending | normalised email | 5 per hour |

## BookingFileMetric

Append-only, without personal data: `type` (`BOOKING_WITH_FILES`, `RESOURCE_DOWNLOADED`, `IMPORT_FINISHED`), `eventTypeId?`, `hostDomain?`, `succeeded?`, `durationMs?`, `createdAt`.

## Changes to existing enums and schemas

- `WebhookTriggerEvents`: add `BOOKING_ATTACHMENTS_CHANGED`.
- `BookingAuditAction`: add `FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED`, `FILE_REUSED`.
- Booking field type (`packages/prisma/zod-utils.ts`): add `attachments` with `maxFiles` (1–5, default 3) and `allowLinks` (default true).
- `Feature`: seed `booking-attachments`, disabled.

## Retention

| Condition | Deleted |
|---|---|
| Booking ended | 90 days after `Booking.endTime` |
| Booking cancelled or rejected, or seat cancelled | 30 days after `cancelledAt`, if earlier |
| Staged upload | At `expiresAt` |
| Event type resource | When the host removes it, or its event type is deleted |

## Accepted types

| Extension | Expected declared type | Opens in browser |
|---|---|---|
| pdf | application/pdf | Yes |
| txt | text/plain | Yes |
| png, jpg/jpeg, gif, webp | image/png, image/jpeg, image/gif, image/webp | Yes |
| svg | image/svg+xml | Yes, script disabled |
| csv, doc, docx, xls, xlsx, ppt, pptx, heic, zip | any | No, downloads |

Acceptance depends on extension only. A mismatched declared type is accepted but always downloads.
