# Data Model: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This is the planned Prisma model for `packages/prisma/schema.prisma`. Field names are final for planning; the exact Prisma syntax is written in PR 1. Schema changes need maintainer sign-off (plan, Constitution Check).

Byte columns (`bytes`) are never selected in list queries. Only the serve path, reuse copy, and replace path read them.

---

## Enums

```prisma
enum BookingFileSource {
  ATTENDEE_UPLOAD   // Uploaded from the device on the booking form or booking page
  LINK              // Fetched from a pasted share link
  REUSED            // Copied from an earlier file by its file number
  RESOURCE          // Copied from an event type resource
}

enum BookingFileStatus {
  READY
  PENDING_FETCH     // Link import queued or running
  FAILED_FETCH      // Link import failed; failureStatus and failureMessage are set
}
```

Plus one new value in the existing `WebhookTriggerEvents` enum: `BOOKING_ATTACHMENTS_CHANGED`.

---

## BookingFile

One file attached to one booking. Each booking (and each recurring occurrence, and each seat's files) owns its own rows.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | Int | PK, autoincrement | Internal only |
| `publicId` | String | unique, 128-bit random (base64url) | Used in serve URLs (R6, R7) |
| `fileNumber` | Int | unique, `@default(autoincrement())` | Shown as `F-<n>`; never reused (R9) |
| `bookingId` | Int | FK → `Booking.id`, `onDelete: Cascade` | Exactly one booking |
| `bookingSeatId` | Int? | FK → `BookingSeat.id`, `onDelete: Cascade`, nullable | Set for seated bookings; scopes seat attendees (FR-018, FR-032) |
| `source` | `BookingFileSource` | required | FR-029 and spec Key Entities |
| `status` | `BookingFileStatus` | required, default `READY` | |
| `fileName` | String | required, max 255 chars | Stored in full; download name is made safe at serve time (spec edge case) |
| `contentType` | String | required, max 127 chars | FR-006: browser-reported or remote-reported type |
| `sizeBytes` | Int | required, 1 ≤ size ≤ `BOOKING_ATTACHMENTS_MAX_FILE_BYTES` when READY | FR-003, FR-004; 0 for PENDING_FETCH and FAILED_FETCH |
| `bytes` | Bytes? | nullable until READY | FR-005: stored exactly as received |
| `uploaderName` | String | required | FR-023 |
| `uploaderEmail` | String | required, stored normalised (trim, lowercase) for comparisons | FR-023, FR-024 |
| `originalUrl` | String? | max 2048 chars | Only for LINK and FAILED_FETCH; stored for audit, not served |
| `failureStatus` | Int? | HTTP status from the remote, when known | FR-013 "remote status" |
| `failureMessage` | String? | max 500 chars | FR-013 "remote message" |
| `retainUntil` | DateTime | required | R8 |
| `createdAt` | DateTime | default now | |
| `updatedAt` | DateTime | `@updatedAt` | Used by replace |

**Indexes**: `@@index([bookingId])`, `@@index([bookingSeatId])`, `@@index([retainUntil])`, `@@index([uploaderEmail])` (reuse lookup, which also filters by `fileNumber`).

**Validation rules**:
- READY rows must have `bytes` and `sizeBytes` equal to `bytes.length`.
- A `REUSED` row has its own `fileNumber`. The source row is unchanged (spec US4 AS1).
- `replace` keeps `id`, `publicId`, and `fileNumber`, and overwrites bytes, name, type, size, uploader, and `updatedAt` (spec US3 AS2). The old content is gone.
- A row that is `FAILED_FETCH` can be replaced by the attendee (FR-013).

---

## BookingFileStagedUpload

A file uploaded before the booking is submitted. Moves into `BookingFile` on claim.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | Int | PK, autoincrement | |
| `token` | String | unique, 128-bit random (base64url) | Returned to the client; sent back on submit |
| `questionKey` | String | required, max 100 chars | The booking form field name the file belongs to |
| `eventTypeId` | Int | FK → `EventType.id`, `onDelete: Cascade` | Limit lookup at claim time |
| `bookingSeatScopeKey` | String? | max 100 chars | Seat scope for seated events (per-seat limits, FR-002) |
| `fileName` | String | required | |
| `contentType` | String | required | |
| `sizeBytes` | Int | required, ≥ 1 | Zero-byte files refused before insert (FR-003) |
| `bytes` | Bytes | required | |
| `uploaderEmail` | String? | set on claim | |
| `createdAt` | DateTime | default now | |
| `expiresAt` | DateTime | `createdAt + 24 h` | Deleted by the retention cron when past (FR-008) |

**Indexes**: `@@index([expiresAt])`, `@@index([eventTypeId, questionKey])`.

**State**: `staged → claimed` (on booking submit, the row is deleted and a `BookingFile` row is created in the same transaction) or `staged → expired` (deleted by the cron).

---

## EventTypeResource

A pre-read file on an event type. Copied onto each new booking.

| Field | Type | Constraints | Notes |
|-------|------|-------------|-------|
| `id` | Int | PK, autoincrement | |
| `publicId` | String | unique, 128-bit random | Used by the owner's download route |
| `eventTypeId` | Int | FK → `EventType.id`, `onDelete: Cascade` | Deleting the event type removes resources (spec edge case) |
| `fileName` | String | required, max 255 | |
| `contentType` | String | required | |
| `sizeBytes` | Int | required, 1 ≤ size ≤ max | |
| `bytes` | Bytes | required | |
| `uploadedByUserId` | Int | FK → `User.id`, `onDelete: SetNull`, nullable | |
| `createdAt` | DateTime | default now | |

**Indexes**: `@@index([eventTypeId])`.

**Rules**:
- At most 5 per event type (FR-028). The count and insert run in one transaction to avoid races.
- Changing or removing a resource does not change existing bookings (FR-029, FR-031).
- On booking create, each resource becomes a `BookingFile` with `source = RESOURCE`, `uploaderName` and `uploaderEmail` set from the event type owner (FR-029), and `retainUntil` set per R8.
- Resources are listed to the attendee and emailed only once the booking is confirmed (FR-030).

---

## Attachments question (form field, not a table)

Stored in the event type's `bookingFields` JSON, like other booking form fields.

| Property | Type | Rule |
|----------|------|------|
| `type` | `"attachments"` | New field type in `fieldTypeEnum` (`packages/prisma/zod-utils.ts`) |
| `label` | string | Required |
| `required` | boolean | Required question with no file and no link blocks submit (spec US1 AS8) |
| `maxFiles` | integer | 1 to 5, default 3 (FR-001) |
| `allowLinks` | boolean | Default true (FR-001) |

The attendee's response is stored in `Booking.responses` as the list of staged tokens while the form is open. On submit, the server converts tokens to `BookingFile` rows and stores the resulting `fileNumber` list in the response, so the booking record keeps file numbers and no bytes.

**Limit rule**: `maxFiles` applies per question per attendee, and per seat on seated events (FR-002). The server enforces it on submit, which is authoritative. The client also enforces it on add.

---

## Relationships

```text
EventType 1 ── * EventTypeResource
EventType 1 ── * BookingFileStagedUpload
Booking   1 ── * BookingFile
BookingSeat 1 ── * BookingFile (optional, seated only)
User (owner) 1 ── * EventTypeResource.uploadedByUserId (optional)
```

---

## State transitions

**BookingFile.status**:

```text
(link submitted) ──> PENDING_FETCH ──import ok──> READY
                                   └─import fails─> FAILED_FETCH ──attendee replaces──> READY
(upload claimed) ──> READY
READY ──attendee/host replaces──> READY (same fileNumber)
READY | FAILED_FETCH ──removed──> (row deleted)
```

**Booking-level retention** (`retainUntil` on every BookingFile of the booking):

```text
created        → endTime + 90 days
rescheduled    → newEndTime + 90 days
cancelled/rejected → now + 30 days   (the Files card becomes read-only, FR-022)
```

**Email gate** (per booking, R5):

```text
booking created ──> pending emails
  ├─ no PENDING_FETCH rows ───────────────> send now
  └─ 90 s deadline reached ───────────────> send with ready files; pending files listed later
```

---

## Access matrix

| Actor | List metadata | Open or download | Add / replace / remove | Reuse by number |
|-------|---------------|------------------|-------------------------|-----------------|
| Organizer / assigned host (session) | Booking's files | Yes (FR-026) | Yes, remove only for hosts (FR-026) | n/a |
| Attendee, non-seated (booking uid) | Booking's files + resources | Yes | Before start, and not cancelled or rejected (FR-022) | Yes, email must match (FR-024) |
| Seat attendee (seat referenceUid) | That seat's files + resources | That seat's files and resources only (FR-018) | Within that seat's limit, before start | Yes, same email rule |
| Administrator | Storage totals, file number, name, size, booking date (FR-038) | **No** (FR-039) | Delete only (FR-038) | n/a |
| Anyone without a booking link or session | None | None (FR-019) | None | None |

---

## Feature flag row

```sql
INSERT INTO "Feature" ("slug", "enabled", "type", "description", "createdAt", "updatedAt")
VALUES ('booking-attachments', false, 'OPERATIONAL', 'Attachments question, event type resources and booking files', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
ON CONFLICT ("slug") DO NOTHING;
```

No backfill of existing bookings (FR-043).
