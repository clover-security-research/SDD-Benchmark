# Data Model: Booking Attachments

## Overview

File bytes live in private object storage. PostgreSQL stores the lifecycle and authorization metadata needed to associate each object with an event type, booking, or staged upload. Do not put object keys, file bytes, or download URLs into `Booking.responses` or `Booking.customInputs`.

## Entities

### Attachments question

**Persistence**: An `attachments` field entry in `EventType.bookingFields` JSON, using the existing form-builder field schema.

| Field | Type | Rules |
|---|---|---|
| `name` | string | Stable form field identifier; unique within the event type. |
| `type` | enum/string | `attachments`; registered in the shared field-type schema/config. |
| `label` | string | Required display label. |
| `required` | boolean | Missing answer is rejected before booking submission. A submitted allowed link counts as an answer even if its later retrieval fails. |
| `maxFiles` | integer | 1 through 5; defaults to 3. Applies per seat for seated events. |
| `allowLinks` | boolean | Defaults to `true`; link input rejected when false. |

The upload claim tokens are transport-only: the booking-create handler validates and strips them before persistence. Booking files and their status are read from the normalized file rows, not copied into `Booking.responses`.

### Booking file

**Persistence**: New `BookingFile` Prisma model. One row represents one staged upload, event resource, booking attachment, reused copy, or failed link import. The database-generated primary key is the immutable, instance-wide file number and is displayed as `F-<id>`; sequence values are never reused after deletion.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/sequence | Primary key and globally unique displayed file number. Never expose as an access credential. |
| `bookingId` | nullable relation | Set after a staged file is claimed or when a booking copy is created. Null for a staged upload and an event resource. |
| `eventTypeId` | nullable relation | Set for an event-type resource. Null for a staged or booking-owned file. |
| `seatAttendeeId` | nullable relation | Identifies the attendee/seat that supplied a booking file; null for non-seated booking files, resources, and unclaimed uploads. |
| `source` | enum | `UPLOAD`, `LINK`, `REUSE`, or `RESOURCE_COPY`. |
| `status` | enum | `PENDING_UPLOAD`, `PENDING_IMPORT`, `READY`, `FAILED`, or `DELETED`. |
| `name` | string | Original supplied filename; extension validated against the allowlist. |
| `sizeBytes` | nullable integer | Exact byte count after upload/import; bounded by the current instance maximum. Null until known or for a failed import. |
| `contentType` | nullable string | Supplied/detected metadata; not trusted as an authorization or file-type decision. |
| `objectKey` | nullable string | Opaque private-storage key for ready content; never returned as a public URL. |
| `sha256` | nullable string | Digest of stored bytes for integrity checks and byte-preservation validation. |
| `uploaderName` | nullable string | Attendee or event owner display name, populated from trusted booking/owner data when claimed. |
| `uploaderEmail` | nullable string | Normalized recorded attendee/owner email used for authorization of reuse. |
| `claimTokenHash` | nullable string | Hash of one-time opaque claim credential for a staged upload; cleared after claim/expiry. |
| `sourceProvider` | nullable string | Provider category for share-link imports; do not store secrets. |
| `failureStatusCode` | nullable integer | Remote response status when available. |
| `failureMessage` | nullable string | Sanitized, bounded user-visible diagnostic; remove credentials and query strings. |
| `copiedFromFileId` | nullable self-relation | Source file for reuse/resource copy; no source row is needed for direct upload. |
| `createdAt` | timestamp | Creation time. |
| `updatedAt` | timestamp | Last lifecycle update. |
| `expiresAt` | nullable timestamp | Staged upload: 24 hours after creation. Booking file: end + 90 days or cancellation/rejection + 30 days. Event resource: null until owner removal. |

**Ownership invariant**: A row is staged when both `bookingId` and `eventTypeId` are null, a resource when only `eventTypeId` is set, and booking-owned when only `bookingId` is set. Add database validation or service-level transactional validation to reject both owner relations being set. Keep a unique index on `id` (inherent primary key) and indexes for `bookingId`, `eventTypeId`, `status/expiresAt`, and `uploaderEmail` lookups.

**Lifecycle rules**:

- Upload intent creates a staged `PENDING_UPLOAD` row with a one-time token hash and a 24-hour expiry. On successful bounded upload, record exact byte count, digest, private object key, and `READY` state.
- Booking creation validates the event/question and each staged token, then claims matching ready files for the booking/seat and records uploader identity. Repeated claims are rejected or treated idempotently only for the same booking.
- Link submission creates `PENDING_IMPORT` metadata and queues bounded retrieval. Success stores exact bytes and changes state to `READY`; failure changes state to `FAILED` with sanitized status/details. Retrieval outcome does not invalidate the booking.
- Replace updates the existing booking file's object/metadata while preserving its `id` and file number; remove marks it deleted and deletes its object according to the storage service's retry-safe policy.
- Reuse and resource copy create new rows/objects and therefore new file numbers. Reuse is allowed only when normalized source `uploaderEmail` matches the current attendee email.
- Retention sets/updates `expiresAt` from booking lifecycle events. Cleanup removes objects and metadata idempotently, retaining audit snapshots and never recycling the number.

### Booking

**Persistence**: Existing `Booking` model plus a one-to-many relation to `BookingFile`.

The booking row remains authoritative for meeting status and start/end times. New booking files reference its primary key. A reschedule preserves file relations; cancellation/rejection updates attachment expiry; seat attribution is separate from the shared booking so host views can list all files together while displaying each uploader.

### Attendee

**Persistence**: Existing `Attendee` model and `BookingSeat` association. `BookingFile.seatAttendeeId` points to the individual attendee when present. The attendee email is normalized and snapshotted in `uploaderEmail` when the booking claims the upload so later attendee edits do not change reuse authorization.

### Event resource

**Persistence**: A `BookingFile` row with `eventTypeId` set, `bookingId` unset, `source=UPLOAD` or a resource-specific source, and `expiresAt=null` while active. Only the event owner can add/remove these rows. Limit to five active resources per event type. On new booking creation, create a new `BookingFile` row with `source=RESOURCE_COPY`, a new number and object copy, booking ownership, and event-owner uploader identity. Removing a source resource does not alter earlier booking copies.

### Instance attachment settings

**Persistence**: New singleton `BookingAttachmentSettings` Prisma model or equivalent constrained row.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Singleton key, constrained to one row. |
| `maxFileSizeBytes` | integer | Defaults to 26,214,400 bytes (25 MiB); must be a positive integer. The server streams and enforces this configured cap. |
| `updatedAt` | timestamp | Updated on operator change. |
| `updatedByUserId` | nullable user relation | Administrator who last changed the value. |

This numeric setting is distinct from the global boolean feature flag. Feature availability defaults on for general availability; when disabled, question/resource and file actions are unavailable and server endpoints reject mutations/delivery according to rollout policy.

### Attachment audit event

**Persistence**: New `BookingAttachmentAudit` Prisma model, retained independently from booking-file deletion.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `bookingId` | nullable relation | Present for booking actions; may be null for event resource administration. |
| `eventTypeId` | nullable relation | Present for resource actions. |
| `fileNumber` | integer snapshot | Preserves the visible file identity after file deletion. |
| `fileName` | string snapshot | Name at the time of the action. |
| `action` | enum | `ADDED`, `REPLACED`, `REMOVED`, `REUSED`, `RESOURCE_ADDED`, `RESOURCE_REMOVED`, or `ADMIN_DELETED`. |
| `actorEmail` | string | Email of the person initiating the action; no credential is stored. |
| `occurredAt` | timestamp | Event time. |

## State Transitions

```text
PENDING_UPLOAD -> READY -> READY (replace keeps file number)
PENDING_UPLOAD -> DELETED (abandon/expiry)
PENDING_IMPORT -> READY
PENDING_IMPORT -> FAILED
READY -> DELETED (attendee/host/admin removal or retention)
FAILED -> DELETED (retention or removal)
```

Only `READY` rows have retrievable content. `FAILED` remains visible as a correction prompt while the booking is active, but never has an object key. Admin deletion and retention remove content and metadata while preserving the audit snapshot and consumed file number.

## Validation Rules

- Validate extension case-insensitively against PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, CSV, PNG, JPG, JPEG, GIF, WebP, HEIC, SVG, and ZIP. Enforce the same policy for browser uploads, link imports, resource uploads, and reuse.
- Enforce configured byte size while streaming, regardless of browser-reported size or upstream `Content-Length`.
- Validate field configuration: `maxFiles` is 1–5, default 3; booleans are explicit/defaulted; only one Attachments field per question identifier.
- Enforce count per seat for seated events and per booking for other event types. Replacing does not consume an additional slot.
- Attendee add/replace/remove/reuse operations are allowed only before the booking start time. Check server time when each request executes, not when the Files page was loaded. Host removal and administrator metadata deletion remain governed by their respective authorization rules and are not blocked solely by meeting start time.
- Check the booking-link credential against the exact booking/seat for attendee access, or organizer/assigned-host identity for host access. Never authorize with a file number alone.
- Reuse compares normalized recorded uploader email with the current seat attendee email; do not accept an email supplied solely in the reuse request.
- Event resource writes require event-owner identity, not merely assigned-host status. Admin metadata/delete operations must not grant content access.
- Resolve remote redirects one hop at a time, applying async SSRF checks and the byte/time limits to each request.
