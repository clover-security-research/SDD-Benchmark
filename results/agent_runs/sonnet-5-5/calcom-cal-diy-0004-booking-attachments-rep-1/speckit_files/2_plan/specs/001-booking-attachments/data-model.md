# Data Model: Booking Attachments

Names are logical; exact Prisma field naming follows `schema.prisma` conventions. Schema changes need reviewer
approval (CLAUDE.md "ask first") and ship as the first delivery slice.

## Enums

| Enum | Values | Notes |
|------|--------|-------|
| `BookingAttachmentKind` | `STAGED`, `BOOKING`, `RESOURCE` | Lifecycle position of the row |
| `BookingAttachmentOrigin` | `UPLOAD`, `LINK`, `REUSE`, `RESOURCE` | How the file arrived |
| `BookingAttachmentState` | `READY`, `IMPORTING`, `FAILED` | `FAILED` carries a reason code |
| `WebhookTriggerEvents` (existing) | + `BOOKING_ATTACHMENTS_CHANGED` | Additive |
| `BookingAuditAction` (existing) | + `FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED`, `FILE_REUSED` | Additive |

DTO layer uses string-literal unions for these (`data-dto-boundaries`).

## BookingAttachment (metadata)

| Field | Type | Rules |
|-------|------|-------|
| `id` | cuid/uuid string, PK | Internal id; not shown as a credential |
| `fileNumber` | Int, unique, `@default(autoincrement())` | Instance-wide F-n; never reused (FR-010). Assigned at insert, including for staged rows |
| `kind` | `BookingAttachmentKind` | `STAGED` until claimed |
| `origin` | `BookingAttachmentOrigin` | |
| `state` | `BookingAttachmentState` | `IMPORTING` only for `origin=LINK` before fetch completes |
| `failureReason` | enum-coded string, nullable | Fixed set (see research R7); never remote text |
| `stagedHandle` | string, unique, nullable | 128-bit random; only for `STAGED`; nulled on claim |
| `stagedVisitorKey` | string, nullable, indexed | HMAC of IP+cookie, for rate/pending cap |
| `stagedExpiresAt` | DateTime, nullable, indexed | `now+24h` |
| `bookingId` | Int, nullable FK → `Booking` (`onDelete: Cascade`) | Set on claim |
| `bookingSeatId` | Int, nullable FK → `BookingSeat` | Set for seat attendees (FR-021) |
| `eventTypeId` | Int, nullable FK → `EventType` (`onDelete: Cascade`) | Only for `RESOURCE` templates |
| `addedByUserId` | Int, nullable | Event-type owner for resources (FR-020) |
| `addedByName` / `addedByEmail` | string | Recorded for host display, reuse matching (lower-cased email) |
| `name` | string (≤ 255) | Sanitised plain text |
| `contentType` | string (≤ 255) | As sent by the sender; stored only, never echoed |
| `size` | Int (bytes) | > 0 and ≤ configured limit |
| `sourceUrl` | string, nullable | Original link; query string stripped before any logging |
| `storageKey` | string | Locator in the byte store |
| `storageKind` | `DATABASE` / `S3` | Per-row so switching stores does not orphan old files |
| `createdAt` / `updatedAt` | DateTime | |

**Indexes**: `(bookingId)`, `(bookingId, bookingSeatId)`, `(eventTypeId, kind)`, `(kind, stagedExpiresAt)`,
`(stagedVisitorKey, kind)`, `(addedByEmail)`.

**Constraints (enforced in services, mirrored by CHECKs where Prisma allows raw SQL in the migration)**:

- `STAGED` ⇒ `stagedHandle` and `stagedExpiresAt` set, `bookingId` null.
- `BOOKING` ⇒ `bookingId` set.
- `RESOURCE` ⇒ `eventTypeId` set, `bookingId` null; at most 5 per event type (FR-019), checked in a transaction.
- Per attendee/seat count ≤ question `maxFiles` (FR-007), checked in the same transaction as the insert.

## BookingAttachmentContent (bytes, DB store only)

| Field | Type | Rules |
|-------|------|-------|
| `attachmentId` | PK/FK → `BookingAttachment` (`onDelete: Cascade`) | 1:1 |
| `data` | `Bytes` | Exactly the received bytes |

Rows exist only when `storageKind=DATABASE`. S3 objects are removed explicitly by the service before the metadata row.

## Attachments question (booking field config, not a table)

Stored inside `EventType.bookingFields` JSON as a field with `type: "attachments"`:

| Key | Type | Default |
|-----|------|---------|
| `label` | string | |
| `required` | boolean | false |
| `maxFiles` | int 1–5 | 3 |
| `allowLinks` | boolean | true |

Booking `responses[fieldName]` after creation holds a read-only summary (`[{ fileNumber, name }]`), not tokens.

## Batch marker (email gate)

`Booking.metadata` (existing JSON) gets `attachmentsEmailsReleasedAt` (ISO string) to make the 90-second email release
idempotent. If a dedicated column is preferred by reviewers, it is a one-column addition to this slice.

## Relationships

```text
EventType 1 ──< BookingAttachment (kind=RESOURCE, template)
Booking   1 ──< BookingAttachment (kind=BOOKING)
BookingSeat 1 ──< BookingAttachment (seated bookings)
BookingAttachment 1 ── 0..1 BookingAttachmentContent
```

Deleting a booking or event type cascades metadata rows in the database. Because cascade cannot remove S3 objects,
every deletion path (booking delete, user delete, event-type delete) must call the attachment service first so stored
content is removed before the rows disappear; these call sites are listed in tasks.

## State transitions

```text
STAGED ──claim──▶ BOOKING (READY)         upload path
STAGED ──24h────▶ (deleted)               abandoned
BOOKING IMPORTING ──fetch ok──▶ READY
BOOKING IMPORTING ──fetch fail/timeout/size──▶ FAILED(reason)
FAILED ──replace (new link or file)──▶ READY/IMPORTING   same fileNumber
READY  ──replace──▶ READY                                 same fileNumber, new bytes
READY/FAILED ──remove──▶ (deleted)
BOOKING ──retention (90d after end / 30d after cancel)──▶ (deleted)
RESOURCE ──host remove──▶ (deleted)   copies on earlier bookings are unaffected
```

## Validation rules (summary)

- Extension must be on the FR-003 list; 0-byte and over-limit refused during streaming.
- Name: strip control chars, path separators, bidi controls; collapse whitespace; ≤ 255 chars; rendered as text only.
- Links: http/https, no embedded credentials, passes SSRF-safe fetch rules; only when `allowLinks`.
- Reuse: earlier file `origin`/`kind=BOOKING`, `addedByEmail` equals this booking's attendee email, requester supplies the earlier booking uid (and seat uid when seated), and the earlier file belongs to that booking; any failure returns one generic error.
- Attendee mutations only while `now < booking.startTime`, booking not cancelled, file added by that attendee (seat), never `origin=RESOURCE`.
