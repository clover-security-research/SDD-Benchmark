# Data Model: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Prisma models are planned for `packages/prisma/schema.prisma` in PR 1. Names are proposals; field types follow the repo's conventions (`Int` autoincrement ids, `DateTime`, `Json`, string-literal status values mapped to DTO unions).

## Entities

### BookingAttachment

One file attached to one booking. Spec Key Entity "Booking Attachment".

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | Autoincrement |
| `fileNumber` | Int, unique | From `booking_attachment_number_seq`. Displayed as `F-<n>`. Never reused (FR-018) |
| `bookingId` | Int, FK → `Booking.id` | `onDelete: Cascade` |
| `bookingSeatId` | Int?, FK → `BookingSeat.id` | Set for seated bookings (FR-038). Null for non-seated |
| `attendeeId` | Int?, FK → `Attendee.id` | Uploader when it is an attendee. Null for host or resource |
| `ownerUserId` | Int?, FK → `User.id` | Set for event type resources (owner, FR-035) and host uploads |
| `source` | String | `UPLOAD` \| `LINK` \| `REUSE` \| `RESOURCE` (spec: uploaded, pasted link, reused, resource) |
| `status` | String | `READY` \| `FAILED` \| `PENDING_IMPORT` |
| `failureReason` | String? | Short code, e.g. `UNSUPPORTED_TYPE`, `TOO_LARGE`, `TIMEOUT`, `NOT_FOUND`, `NOT_A_FILE` |
| `failureMessage` | String? | Remote status and message for link failures (FR-014) |
| `sourceUrl` | String? | Pasted link as received. Only for `LINK` |
| `fileName` | String | As received (Edge Case). Sanitised only at render or header time |
| `contentType` | String | From upload or remote response (FR-006) |
| `sizeBytes` | Int | Byte length of stored content (FR-005) |
| `uploaderName` | String? | Snapshot at attach time |
| `uploaderEmail` | String? | Snapshot at attach time. Compared normalised (FR-032) |
| `createdAt` | DateTime | |
| `updatedAt` | DateTime | `@updatedAt` |
| `replacedAt` | DateTime? | Set when content replaced (FR-026) |
| `removedAt` | DateTime? | Soft-remove marker for audit; hard delete happens in retention |

Indexes: `@@index([bookingId])`, `@@index([bookingSeatId])`, `@@index([uploaderEmail])` (reuse lookup), `@@index([ownerUserId])` (admin storage view).

Constraints: `fileNumber` unique. Application-level check that `source = RESOURCE` implies `ownerUserId` set and `attendeeId` null.

### BookingAttachmentContent

Bytes for one attachment. Kept separate so booking and listing queries never read blobs (plan, R-2).

| Field | Type | Notes |
|-------|------|-------|
| `attachmentId` | Int, PK, FK → `BookingAttachment.id` | `onDelete: Cascade` |
| `content` | Bytes | Stored exactly as received (FR-005) |
| `sha256` | String | Hex digest, for SC-004 verification and dedupe-free integrity checks |

### BookingAttachmentStaging

A file or pasted link not yet attached to a booking. Spec Key Entity "Staged Upload".

| Field | Type | Notes |
|-------|------|-------|
| `id` | String, PK | UUID v4 (returned to client; not guessable) |
| `kind` | String | `UPLOAD` \| `LINK` |
| `status` | String | `READY` \| `PENDING_IMPORT` \| `FAILED` \| `CLAIMED` |
| `sourceUrl` | String? | For `LINK` |
| `fileName`, `contentType`, `sizeBytes` | as above | |
| `content` | Bytes? | For `UPLOAD` only. Links store bytes after import |
| `failureReason`, `failureMessage` | String? | As above |
| `createdByEmail` | String? | Email at staging time, for the 24 h upload owner check |
| `createdAt` | DateTime | |
| `expiresAt` | DateTime | `createdAt + 24 h` (FR-012) |
| `claimedAt` | DateTime? | Set when attached |
| `claimedBookingId` | Int? | Set when attached |
| `claimedBy` | Json? | Uploader snapshot (`attendeeId`, `bookingSeatId`, `uploaderName`, `uploaderEmail`) written at claim, so a link that settles after confirmation is attached to the right uploader. Added during implementation |

Index: `@@index([expiresAt])` for the retention job. Staged rows are not visible to other users; `id` is the capability.

### EventTypeResource

A file attached to an event type, copied onto each new booking. Spec Key Entity "Event Type Resource" (FR-034..037).

| Field | Type | Notes |
|-------|------|-------|
| `id` | Int, PK | |
| `eventTypeId` | Int, FK → `EventType.id` | `onDelete: Cascade` |
| `ownerUserId` | Int, FK → `User.id` | Owner at upload (FR-035 "owned by the event type owner") |
| `fileName`, `contentType`, `sizeBytes` | as above | |
| `sha256` | String | |
| `position` | Int | 1 to 5 (FR-034) |
| `createdAt`, `updatedAt` | DateTime | |

Content is stored in `EventTypeResourceContent` (same shape as `BookingAttachmentContent`, keyed by `resourceId`). Resources are never returned on public booking pages without a booking link (FR-036).

### Seed: Feature flag

Row `Feature { slug: "booking-attachments", enabled: false, type: OPERATIONAL, description: "..." }` inserted with `ON CONFLICT ("slug") DO NOTHING` (FR-054, FR-055).

## Value objects (no table)

- **AttachmentsQuestion** (stored in `EventType.bookingFields` Json, FR-001/002): `{ type: "attachments", name, label, required: boolean, maxFiles: 1..5 (default 3), allowLinks: boolean (default true) }`.
- **FileNumber**: `F-<n>`, `n` a positive integer. Parsed by `lib/fileNumber.ts`; invalid format returns the same generic "not found" response (FR-023).
- **AccessDecision**: `{ allowed: true, attachment } | { allowed: false }`. Returned by `BookingAttachmentAccessService`. The HTTP layer maps `allowed: false` to a single response body.

## Relationships

```
Booking 1 ── * BookingAttachment ── 1 BookingAttachmentContent
Booking 1 ── * BookingSeat 1 ── * BookingAttachment   (seated only)
Attendee 1 ── * BookingAttachment (uploader)
User     1 ── * BookingAttachment (host upload / resource owner)
EventType 1 ── * EventTypeResource ── 1 EventTypeResourceContent
BookingAttachmentStaging ── claimed ──> Booking (claimedBookingId)
```

## State transitions

**Attachment `status`**

```
PENDING_IMPORT --(download ok, type ok, size ok)--> READY
PENDING_IMPORT --(any failure)-------------------> FAILED
FAILED --(attendee replaces with working upload, FR-025/026)--> READY (same fileNumber)
READY --(replace, FR-026)--> READY (same fileNumber, new content; old bytes deleted)
READY|FAILED --(remove by uploader or host, FR-025/027)--> removed (row marked removedAt, bytes deleted; row kept for audit until retention)
```

**Staging `status`**

```
PENDING_IMPORT --> READY | FAILED
READY|FAILED --(booking confirmed, FR-013)--> CLAIMED
any --(expiresAt passed, FR-012)--> deleted
```

**Booking change window**: adds, replacements and removals are accepted while `now < booking.startTime` and `booking.status ∉ {CANCELLED, REJECTED}` (FR-025, Assumption 8). Pending (requires-confirmation) bookings accept changes.

## Validation rules

- Extension allow-list (FR-003): `pdf, doc, docx, xls, xlsx, ppt, pptx, txt, csv, png, jpg, jpeg, gif, webp, heic, svg, zip`. Checked on file name, not on browser MIME type.
- Size: `sizeBytes <= ATTACHMENT_MAX_BYTES` (default 25 MB, operator-configurable, FR-004). Enforced while streaming.
- Count: attendee or seat files `<= question.maxFiles` (FR-013, FR-038). Resources `<= 5` per event type (FR-034).
- Email comparison: `trim().toLowerCase()` on both sides (FR-032).
- Link: passes the async SSRF check at each hop (research R-4). Final response `Content-Type` must not be `text/html` and the name must match the allow-list (FR-016).

## Pagination and bounds

- Files card and host list are capped at 200 rows per booking (40 seats × 5 files, the largest realistic seated case). The list handler returns `total` and an `truncated` flag beyond the cap. Revisit if seated events exceed that size.
- Admin Storage list is paginated (page size 50) and sorted by `createdAt desc`.

## Retention rules (FR-046..048)

| Target | Rule |
|--------|------|
| Staging rows | `expiresAt < now` and not `CLAIMED` → delete |
| Attachments on cancelled or rejected bookings | `booking.cancelledAt or rejectedAt + 30 days < now` → delete |
| Attachments on any booking | `booking.endTime + 90 days < now` → delete |
| Resources | Not subject to retention. Removed only by owner (FR-037) |

Deletes are logged with `fileNumber`, booking id and rule name (FR-048).
