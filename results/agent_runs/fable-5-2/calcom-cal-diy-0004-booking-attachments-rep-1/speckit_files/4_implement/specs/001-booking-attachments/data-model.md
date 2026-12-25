# Phase 1 Data Model: Booking Attachments

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All models are added to `packages/prisma/schema.prisma` (PostgreSQL). Field lists describe the design; exact Prisma syntax is written in the migration PR. Schema changes need maintainer approval (plan.md, gate G10).

## Overview

```text
EventType 1 ── * EventTypeResource * ── 1 AttachmentBlob 1 ── * AttachmentBlobChunk
                                              ▲   ▲
AttachmentUpload * ───────────────────────────┘   │
                                                  │
Booking 1 ── * BookingAttachment * ───────────────┘   (blob is NULL while FETCHING / FAILED)
BookingSeat 1 ── * BookingAttachment
Booking 1 ── 0..1 BookingAttachmentEmailHold
BookingAttachment 1 ── * BookingAttachmentReuseChallenge (as source)
AttachmentLinkFetchLog (standalone)
```

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `AttachmentFileKind` | `PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPEG, GIF, WEBP, HEIC, SVG, ZIP` | Recognised from the extension (`.jpg`/`.jpeg` → `JPEG`). Drives served content type and inline/download |
| `AttachmentSource` | `UPLOAD, LINK, REUSE, RESOURCE` | How the file arrived (spec Key Entities) |
| `AttachmentStatus` | `FETCHING, READY, FAILED` | "Awaiting booking" is the separate `AttachmentUpload` table |
| `AttachmentFailureReason` | `NEEDS_PERMISSION, NOT_FOUND, TOO_LARGE, FILE_TYPE_NOT_ACCEPTED, TIMED_OUT, LINK_NOT_ALLOWED, OTHER` | The fixed list of FR-014 |
| `AttachmentStorageBackend` | `DATABASE, OBJECT_STORE` | Recorded per blob so the backend can be changed without losing old files |
| `AttachmentUploadPurpose` | `BOOKING, RESOURCE` | |
| `WebhookTriggerEvents` (existing) | + `BOOKING_ATTACHMENTS_CHANGED` | Additive |
| `BookingAuditAction` (existing) | + `ATTACHMENT_ADDED, ATTACHMENT_REPLACED, ATTACHMENT_REMOVED, ATTACHMENT_REUSED` | Additive |

## AttachmentBlob — file contents

| Field | Type | Notes |
|-------|------|-------|
| `id` | uuid, PK | |
| `sizeBytes` | Int | Counted from bytes received |
| `sha256` | String | Hex, computed while writing; used for integrity checks (SC-004) |
| `backend` | `AttachmentStorageBackend` | |
| `objectKey` | String? | Object-store key (random, not derived from the name); `NULL` for `DATABASE` |
| `completedAt` | DateTime? | `NULL` while being written; incomplete blobs are never referenced and are collected after 1 h |
| `createdAt` | DateTime | |

Rules: immutable once complete. Deleted only by the retention job when no `AttachmentUpload`, `BookingAttachment` or `EventTypeResource` references it.

## AttachmentBlobChunk — bytes for the database backend

| Field | Type | Notes |
|-------|------|-------|
| `blobId` | uuid, FK → AttachmentBlob, `onDelete: Cascade` | |
| `index` | Int | 0-based |
| `data` | Bytes | Up to 1 MiB |

Primary key `(blobId, index)`. Never selected except by the storage class, one chunk at a time.

## AttachmentUpload — pre-booking upload (and staging for any upload)

| Field | Type | Notes |
|-------|------|-------|
| `id` | uuid, PK | |
| `tokenHash` | String, unique | SHA-256 of the 32-byte random token returned to the uploader. The token itself is not stored |
| `purpose` | `AttachmentUploadPurpose` | |
| `blobId` | uuid, FK → AttachmentBlob | |
| `fileName` | String | Cleaned (FR-009), max 255 |
| `fileKind` | `AttachmentFileKind` | |
| `eventTypeId` | Int?, FK → EventType, `onDelete: Cascade` | Scope: the token can only be attached to a booking of (or as a resource on) this event type. Required unless `bookingId` is set (a booking whose event type was deleted can still have a file replaced) |
| `bookingId` | Int?, FK → Booking, `onDelete: Cascade` | Set when uploaded from the Files card; then the token only works for that booking |
| `bookingSeatId` | Int?, FK → BookingSeat, `onDelete: Cascade` | Set when uploaded with a seat credential |
| `uploadedByUserId` | Int? | Set for `RESOURCE` uploads (session required) |
| `visitorHash` | String | Hash of the client IP (`piiHasher`) for quotas |
| `reservedBy` | uuid? | Submission id that reserved the token |
| `reservedAt` | DateTime? | A reservation older than 10 minutes is treated as released |
| `expiresAt` | DateTime | `createdAt + 24 h` |
| `createdAt` | DateTime | |

Indexes: `tokenHash` (unique), `expiresAt`, `(visitorHash, createdAt)`, `(eventTypeId, createdAt)`.

Rules:
- There is no read path for the contents of an upload. The only operations are reserve, bind (which deletes the row) and expire.
- Reserve is `UPDATE … SET reservedBy = :submission WHERE tokenHash IN (…) AND eventTypeId = :et AND purpose = 'BOOKING' AND expiresAt > now() AND (reservedBy IS NULL OR reservedAt < now() - interval '10 minutes')`; the affected-row count must equal the number of tokens submitted.
- A token is bound to exactly one booking submission (edge case "same upload submitted with two bookings").

## BookingAttachment — a file on a booking

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK, autoincrement | The file number: `F-<id>` (FR-017). Never reused |
| `bookingId` | Int, FK → Booking, `onDelete: Cascade` | Always set |
| `bookingSeatId` | Int?, FK → BookingSeat, `onDelete: SetNull` | Owner seat on seated events, also for per-seat resource rows |
| `recurringEventId` | String? | Copied from the booking for recurring submissions (research R14) |
| `source` | `AttachmentSource` | |
| `status` | `AttachmentStatus` | |
| `failureReason` | `AttachmentFailureReason?` | Only when `FAILED` |
| `blobId` | uuid?, FK → AttachmentBlob, `onDelete: Restrict` | `NULL` while `FETCHING` or when `FAILED` |
| `fileName` | String? | Cleaned; `NULL` until a link is fetched |
| `fileKind` | `AttachmentFileKind?` | `NULL` until a link is fetched |
| `sizeBytes` | Int? | Copy of the blob size for listing and totals without a join |
| `addedByName` | String | From the `Attendee` row (attendee sources) or the organizer (resources) |
| `addedByEmail` | String | Same; lower-cased copy used for reuse matching |
| `addedByAttendeeId` | Int? | Soft reference (no FK), for the audit actor |
| `sourceUrlEncrypted` | String? | Only while `FETCHING`; erased at terminal state (research R12) |
| `sourceHost` | String? | Host name of the pasted link |
| `fetchAttempts` | Int, default 0 | Retries are capped at 5 |
| `fetchLeaseAt` | DateTime? | Claim marker for the fetch task |
| `resourceId` | Int?, FK → EventTypeResource, `onDelete: SetNull` | Origin resource, for collapsing in the host view and for metrics |
| `reusedFromId` | Int? | Soft reference to the source file number, for the audit entry |
| `releasedAt` | DateTime? | Resources only: when the booking (or seat) was confirmed/paid |
| `openCount` | Int, default 0 | Resources only: link-holder opens (FR-043) |
| `deleteAfter` | DateTime | Retention deadline (research R18) |
| `createdAt`, `updatedAt` | DateTime | |

Indexes: `bookingId`, `bookingSeatId`, `recurringEventId`, `deleteAfter`, `blobId`, `(addedByEmail, status)`, `(status, fetchLeaseAt)`.

Validation rules:
- `fileKind` must be one of the accepted kinds; the extension of `fileName` must map to it (FR-002).
- Attendee-source rows (`UPLOAD`, `LINK`, `REUSE`, any status) per booking — or per `bookingSeatId` on seated events — must not exceed the question's `maxFiles`; counted under a row lock on the booking (FR-007). `RESOURCE` rows are not counted.
- `LINK` rows may be created only if the question has `allowLinks`.
- `RESOURCE` rows can be removed only by a host or administrator, never replaced (FR-023).
- A `REUSE` row requires a consumed challenge for the same source and email.

State transitions:

```text
                 bind upload / reuse / resource snapshot
                         │
                         ▼
   (link at booking) → FETCHING ──fetch ok──▶ READY ──replace──▶ READY (new blob, same id)
                         │  ▲                   │
                  fetch fails │ retry with a     └── remove / retention ──▶ (row deleted)
                         ▼  │ new link (≤ 5)
                       FAILED ── remove / retention ──▶ (row deleted)
```

Resource visibility is not a status: it is `releasedAt IS NOT NULL` **and** the booking currently `ACCEPTED`, evaluated at read time.

## EventTypeResource — a pre-read on an event type

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK, autoincrement | Not a file number |
| `eventTypeId` | Int, FK → EventType, `onDelete: Cascade` | |
| `blobId` | uuid, FK → AttachmentBlob, `onDelete: Restrict` | |
| `fileName` | String | Cleaned |
| `fileKind` | `AttachmentFileKind` | |
| `sizeBytes` | Int | |
| `position` | Int | Display order |
| `createdByUserId` | Int? | |
| `createdAt` | DateTime | |

Rules: at most 5 per event type, counted under a lock on the event type row (FR-028). Only users allowed to edit the event type can add or remove. Removing a resource does not affect rows already snapshotted onto bookings (they hold the blob). Managed child event types read the parent's resources.

## BookingAttachmentReuseChallenge — proof of mailbox control for reuse

| Field | Type | Notes |
|-------|------|-------|
| `id` | uuid, PK | |
| `sourceAttachmentId` | Int | Soft reference |
| `emailHash` | String | Hash of the lower-cased email the code was sent to |
| `codeHash` | String | HMAC of the 6-digit code |
| `attempts` | Int, default 0 | Refused at 5 |
| `visitorHash` | String | |
| `bookingId` | Int? | Target booking when requested from the Files card |
| `expiresAt` | DateTime | `createdAt + 15 min` |
| `consumedAt` | DateTime? | Single use |
| `createdAt` | DateTime | |

Indexes: `(emailHash, createdAt)`, `(visitorHash, createdAt)`, `(sourceAttachmentId, emailHash)`.

A row is also written (without sending anything) for ineligible requests so that attempt limits apply equally to misses (FR-027).

## BookingAttachmentEmailHold — defers confirmation emails while links are fetched

| Field | Type | Notes |
|-------|------|-------|
| `bookingId` | Int, PK, FK → Booking, `onDelete: Cascade` | |
| `emailKind` | String | Which email set to send (`confirm`, `request`, `reschedule`) |
| `dueAt` | DateTime | `createdAt + 90 s` |
| `releasedAt` | DateTime? | Set once by a conditional update; the setter sends the emails |
| `createdAt` | DateTime | |

## AttachmentLinkFetchLog — reporting (FR-043) without the link

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK, autoincrement | |
| `host` | String | Destination host only (FR-015) |
| `outcome` | String | `OK` or an `AttachmentFailureReason` |
| `durationMs` | Int | |
| `createdAt` | DateTime | Pruned after 90 days |

Index: `(createdAt, host)`.

## Changes to existing data

| Where | Change |
|-------|--------|
| `Feature` | Seed row `booking-attachments`, `enabled = false`, type `OPERATIONAL` (FR-045) |
| `EventType.bookingFields` (JSON) | May contain one field of type `attachments` with `maxFiles` (1–5, default 3) and `allowLinks` (default true). No column change |
| `Booking.responses`, `BookingSeat.data` | Unchanged; the Attachments question stores nothing here |
| `Booking`, `BookingSeat`, `EventType` | Back-relations only |
| `Task` | New task types `fetchBookingAttachmentLink`, `releaseBookingAttachmentEmails` (payload JSON) |
| `BookingAudit` | New actions; `data` holds `{ number, fileName, sizeBytes, source, via: "booking_link" | "host" | "admin" | "system", replacedSha256? }` — never the pasted link |

## DTOs (`packages/lib/dto/BookingAttachmentDto.ts`)

| DTO | Fields | Used by |
|-----|--------|---------|
| `BookingAttachmentDto` | `number` (`F-<n>`), `name`, `sizeBytes`, `kind`, `source`, `status`, `failureReason`, `sourceHost`, `addedBy { name, email }`, `canReplace`, `canRemove`, `openUrl`, `downloadUrl`, `released` | Files card, host details |
| `BookingAttachmentSummaryDto` | `number`, `name`, `sizeBytes`, `kind`, `url` | Emails, webhooks |
| `EventTypeResourceDto` | `id`, `name`, `sizeBytes`, `kind`, `position` | Resources tab |
| `AttachmentUploadResultDto` | `token`, `name`, `sizeBytes`, `kind` | Upload route |
| `AdminAttachmentDto` | `number`, `name`, `sizeBytes`, `bookingStartTime` | Admin Storage section (no URLs) |

String-literal unions mirror the enums so DTOs do not import Prisma types. For a link holder on a seated booking, `addedBy` is only ever their own identity or the organizer's (resources).

## Requirement coverage

| Requirement | Where it is enforced in the model |
|-------------|-----------------------------------|
| FR-006 | `AttachmentUpload`: token hash, scope columns, reservation, `expiresAt`, no read path |
| FR-007 | Count of attendee-source rows per booking/seat under lock |
| FR-015 | `sourceUrlEncrypted` erased at terminal state; `AttachmentLinkFetchLog.host` only |
| FR-017 | `BookingAttachment.id` sequence |
| FR-024 | `addedBy*` copied from `Attendee`, never from input |
| FR-029 / FR-030 | Snapshot rows with `releasedAt`; visibility evaluated with live booking status |
| FR-031 | Shared `AttachmentBlob` |
| FR-033 | `bookingSeatId` ownership; `SetNull` makes orphaned rows host-only |
| FR-039 | `deleteAfter`, `AttachmentUpload.expiresAt`, blob collection |
| FR-043 | `openCount`, `AttachmentLinkFetchLog`, aggregates over `BookingAttachment` |
| FR-044 | `AttachmentBlob.backend`, `objectKey`, `AttachmentBlobChunk` |
