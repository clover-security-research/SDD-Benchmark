# Data Model: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This describes the Prisma models to add in PR 1 (`packages/prisma/schema.prisma`). Field names are proposals in Prisma style. Final names follow the existing conventions (`@@index`, `@map` for enums, `onDelete` choices) during implementation. The schema change needs approval (plan, Constitution Check).

## Entities

### BookingAttachment

One file attached to a booking, a staged upload, or an event type resource.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | Matches the `uuid(7)` pattern used by `BookingAudit` |
| `number` | `Int? @unique` | File number `F-<n>`. Null while staged. Assigned at claim from `booking_attachment_number_seq`. Never reused |
| `bookingId` | `Int?` | FK to `Booking.id`, `onDelete: Cascade`. Null for staged files and resources |
| `eventTypeId` | `Int?` | FK to `EventType.id`, set for resources (`source = EVENT_TYPE_RESOURCE`) |
| `blobId` | `String @db.Uuid` | FK to `BookingAttachmentBlob.id`. No cascade: blobs are removed by the cleanup job once unreferenced |
| `stagedTokenHash` | `String? @unique` | SHA-256 of the staged id returned to the client. Null after claim |
| `name` | `String` | Sanitized file name (`fileName.ts`) |
| `sizeBytes` | `Int` | At most 25 MB by default (FR-002) |
| `contentType` | `String` | Derived from extension (`fileTypes.ts`), never from the uploader |
| `source` | `BookingAttachmentSource` | `UPLOAD`, `LINK`, `REUSE`, `EVENT_TYPE_RESOURCE` |
| `status` | `BookingAttachmentStatus` | `STAGED`, `PENDING_IMPORT`, `READY`, `FAILED` |
| `failureReason` | `String?` | Remote status and message for `FAILED` (FR-009) |
| `sourceUrl` | `String?` | Link as pasted, for `LINK`. Shown to the host and attendee who uploaded it, never exposed publicly |
| `sourceAttachmentId` | `String? @db.Uuid` | For `REUSE`: the original attachment. No FK so originals can be removed independently |
| `uploaderName` | `String?` | From the booking form field of the uploader (FR-013) |
| `uploaderEmail` | `String` | Used for visibility, replace and remove rules, and reuse matching (FR-014, FR-019, FR-024) |
| `attendeeId` | `Int?` | Seat attribution for seated bookings (FR-023). No FK, for audit stability |
| `createdAt` | `DateTime @default(now())` | |
| `updatedAt` | `DateTime @updatedAt` | |

Indexes: `@@index([bookingId])`, `@@index([eventTypeId])`, `@@index([uploaderEmail])`, `@@index([status, createdAt])` (for the staged cleanup), `@@index([blobId])`.

### BookingAttachmentBlob

The bytes of one stored file. Kept apart so that listing never reads content.

| Field | Type | Notes |
|-------|------|-------|
| `id` | `String @id @default(uuid(7)) @db.Uuid` | |
| `bytes` | `Bytes` | `bytea`. Replaced in place on replace; the attachment keeps its number (FR-013) |
| `sha256` | `String` | Integrity check and dedupe aid |
| `createdAt` | `DateTime @default(now())` | |

Invariant: a blob exists only while at least one `BookingAttachment` references it. The cleanup job deletes unreferenced blobs.

### Event type Attachments question (no new table)

The question lives in `EventType.bookingFields` (existing JSON) as a field of type `attachments`:

| Property | Type | Default | Rule |
|----------|------|---------|------|
| `label` | string | "Attachments" | Required |
| `required` | boolean | `false` | FR-001 |
| `maxFiles` | integer | `3` | 1 to 5 (FR-001). Seated per-seat maximum is also 5 (FR-023) |
| `allowLinks` | boolean | `true` | FR-001 |

### Event type resource (no new table)

A `BookingAttachment` with `source = EVENT_TYPE_RESOURCE`, `eventTypeId` set and `bookingId` null. At most 5 per event type (FR-020).

### Sequence

`booking_attachment_number_seq`: a Postgres sequence created in the migration. Only the claim step and resource copy call `nextval`.

## Enums

```text
BookingAttachmentSource: UPLOAD | LINK | REUSE | EVENT_TYPE_RESOURCE
BookingAttachmentStatus: STAGED | PENDING_IMPORT | READY | FAILED
```

Additions to existing enums (PR 8, needs approval):

```text
WebhookTriggerEvents      += BOOKING_ATTACHMENTS_CHANGED
BookingAuditAction        += ATTACHMENT_ADDED | ATTACHMENT_REPLACED | ATTACHMENT_REMOVED | ATTACHMENT_REUSED
```

Feature flag row (PR 1 migration): `Feature { slug: "booking-attachments", enabled: false, type: OPERATIONAL }`.

## State transitions

Staged and claimed:

```text
          stage (upload)                 claim at booking create
(none) ───────────────────▶ STAGED ─────────────────────────────▶ READY
                              │                                     │
                              │ older than 24 h, unclaimed          │ booking cancelled or rejected: 30 days
                              ▼                                     ▼
                          (deleted)                             (deleted)
                                                          booking ended: 90 days
```

Link imports:

```text
(claim with link) ─▶ PENDING_IMPORT ─┬─▶ READY    (fetch succeeded, size and type checked)
                                     └─▶ FAILED   (timeout, 25 MB, non-file response, SSRF refusal, HTTP error)
FAILED ─▶ replaced by attendee (replace keeps the number; status returns to READY)
```

Replace and remove (attendee, before start; host any time):

```text
READY ─replace (uploader or host, before start)─▶ READY   (same number, new blob, new name and size)
READY ─remove (uploader or host, before start; host also after)─▶ (deleted, number not reused)
```

Reuse:

```text
(source) READY ─reuse by number + earlier booking uid + matching email, new booking not started─▶ new row READY (REUSE, new number)
```

## Validation rules

- **Accepted types** (FR-002): extension allowlist: `pdf, doc, docx, xls, xlsx, ppt, pptx, txt, csv, png, jpg, jpeg, gif, webp, heic, svg, zip`. Type recognized from extension only.
- **Size** (FR-002, FR-008, FR-031): at most `ATTACHMENT_MAX_BYTES`, default 25 MB, checked on upload and on the import stream.
- **Count**: per booking, at most the question's `maxFiles` (1 to 5). Per seat, the same limit with a maximum of 5 (FR-023). Per resource list, at most 5 (FR-020).
- **Name**: sanitized before storage (`fileName.ts`).
- **Email**: uploader email must match the booking attendee's email for uploads and reuse (FR-019). Email comparison is case-insensitive and trims whitespace, matching existing booking email handling.
- **Time**: changes are refused once the booking has started (`startTime <= now`), and reuse is refused likewise (FR-019, US3).

## Access rules (summary)

| Action | Allowed for |
|--------|-------------|
| Stage upload / claim | Anyone creating a booking of an event type with the question, while the flag is on |
| List on booking page | Attendee of that booking: their own files plus resources (seated: own seat only). Host: all |
| Open or download | Booking link for the file's booking (matched by uid), or host session (organizer or assigned host) |
| Replace or remove | Uploader before start; host at any time (FR-014) |
| Reuse | Attendee with the earlier file number, the earlier booking uid, and matching email, before start (FR-018, FR-019) |
| Resource upload or remove | Event type owner (FR-020) |
| Storage view and delete | Instance admin, via the admin user page. Never contents (FR-030) |

## Retention

| Trigger | Rule | Source |
|---------|------|--------|
| Staged, unclaimed | Delete 24 h after staging | FR-005 |
| Booking ended | Delete 90 days after `Booking.endTime` | FR-029 |
| Booking cancelled or rejected | Delete 30 days after status change | FR-029 |
| Resource | Kept until removed by owner | FR-029 |
| Unreferenced blob | Deleted in the same daily run | Research decision 3 |
