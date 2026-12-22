# Data Model: Booking Attachments

**Feature**: `001-booking-attachments` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

All changes are additive. No existing column is renamed or removed, and `Booking`, `EventType` and `BookingSeat`
gain only back-relations. The schema changes need approval before implementation (CLAUDE.md "Ask first: schema
changes"). They are grouped into one migration per PR in the split listed in [plan.md](./plan.md).

## Prisma schema additions (`packages/prisma/schema.prisma`)

```prisma
enum BookingAttachmentSource {
  UPLOAD   @map("upload")
  LINK     @map("link")
  REUSE    @map("reuse")
  RESOURCE @map("resource")
}

enum BookingAttachmentStatus {
  STAGED    @map("staged")     // uploaded on the booking form, not yet claimed
  IMPORTING @map("importing")  // link import queued or running
  READY     @map("ready")
  FAILED    @map("failed")     // link import failed; no bytes stored
}

enum BookingAttachmentFailureReason {
  NOT_SHARED_PUBLICLY @map("not_shared_publicly")
  NOT_FOUND           @map("not_found")
  TOO_LARGE           @map("too_large")
  TIMED_OUT           @map("timed_out")
  ADDRESS_NOT_ALLOWED @map("address_not_allowed")
  UNREACHABLE         @map("unreachable")
  UNSUPPORTED_TYPE    @map("unsupported_type")
  EMPTY_FILE          @map("empty_file")
}

enum BookingAttachmentAddedBy {
  ATTENDEE @map("attendee")
  HOST     @map("host")
  SYSTEM   @map("system")   // resource copies
}

model BookingAttachment {
  id                 Int                             @id @default(autoincrement())
  // F-<n>; assigned at claim time from a dedicated sequence (see migration). Null while STAGED.
  fileNumber         Int?                            @unique @default(dbgenerated("nextval('\"BookingAttachment_fileNumber_seq\"')"))
  bookingId          Int?
  booking            Booking?                        @relation(fields: [bookingId], references: [id], onDelete: Cascade)
  seatId             Int?
  seat               BookingSeat?                    @relation(fields: [seatId], references: [id], onDelete: SetNull)
  source             BookingAttachmentSource
  addedBy            BookingAttachmentAddedBy
  status             BookingAttachmentStatus
  failureReason      BookingAttachmentFailureReason?
  failureHttpStatus  Int?
  // Link imports only. Stored without query/fragment for display; the full URL is kept only until the import ends.
  originalUrlDisplay String?
  pendingImportUrl   String?
  importAttempts     Int                             @default(0)
  // Reuse provenance
  reusedFromNumber   Int?
  uploaderName       String
  uploaderEmail      String
  uploaderAttendeeId Int?
  uploaderUserId     Int?
  fileName           String
  declaredType       String
  size               Int                             @default(0)
  storageKey         String?                         @unique
  // Staging
  stagedTokenHash    String?                         @unique
  stagedEventTypeId  Int?
  stagedFieldName    String?
  stagedExpiresAt    DateTime?
  // Retention
  retainUntil        DateTime?
  seatCancelledAt    DateTime?
  createdAt          DateTime                        @default(now())
  updatedAt          DateTime                        @updatedAt

  @@index([bookingId, status])
  @@index([seatId])
  @@index([status, stagedExpiresAt])
  @@index([retainUntil])
}

model EventTypeResource {
  id           Int       @id @default(autoincrement())
  eventTypeId  Int
  eventType    EventType @relation(fields: [eventTypeId], references: [id], onDelete: Cascade)
  fileName     String
  declaredType String
  size         Int
  storageKey   String    @unique
  position     Int       @default(0)
  createdById  Int?
  createdAt    DateTime  @default(now())
  updatedAt    DateTime  @updatedAt

  @@index([eventTypeId])
}

// Bytes for the default (database) storage adapter. Not used when S3 is configured.
model BookingAttachmentBlob {
  storageKey String   @id
  data       Bytes
  createdAt  DateTime @default(now())
}
```

Back-relations: `Booking.attachments BookingAttachment[]`, `BookingSeat.attachments BookingAttachment[]` and
`EventType.resources EventTypeResource[]`.

Enum extensions:

- `WebhookTriggerEvents` gains `BOOKING_ATTACHMENTS_CHANGED`.
- `BookingAuditAction` gains `FILE_ADDED @map("file_added")`, `FILE_REPLACED @map("file_replaced")`, `FILE_REMOVED @map("file_removed")` and `FILE_REUSED @map("file_reused")`.

Migrations:

1. `CREATE SEQUENCE "BookingAttachment_fileNumber_seq" START 1000;` (numbers look like `F-1042` from day one), the tables, indexes and enums.
2. Enum value additions (`ALTER TYPE … ADD VALUE`). These go in a separate migration because Postgres can't use a new enum value in the same transaction.
3. Seed the feature flag: `INSERT INTO "Feature" (slug, enabled, type, description, …) VALUES ('booking-attachments', false, 'OPERATIONAL', 'Booking attachments and event type resources', …) ON CONFLICT DO NOTHING;`

> **Why `fileNumber` has a DB default but is nullable**: rows are inserted as `STAGED` with an explicit
> `fileNumber: null`. The claim `UPDATE` sets `fileNumber = nextval(...)` through `$executeRaw`, or a
> repository-level raw fragment, because Prisma `updateMany` can't call `nextval`. Link and resource rows created inside the
> booking transaction get their number from the default on insert.

## Entity details

### BookingAttachment

| Field | Rules |
|-------|-------|
| `fileNumber` | Unique, instance-wide, never reused. Rendered as `F-${n}`. Parsed with `/^F-(\d{1,10})$/`. Kept on replace (FR-011). |
| `fileName` | 1–255 characters after trimming. Control characters (`\x00-\x1F\x7F`) and path separators are replaced with `_`. Duplicates are allowed. |
| extension | Derived from `fileName`, lower-cased. Must be in `ALLOWED_EXTENSIONS` (FR-002). Not stored separately. |
| `declaredType` | Stored as received, up to 255 characters, `application/octet-stream` if missing (FR-004). Never used on its own to decide inline display (see `resolveServeDisposition`). |
| `size` | `> 0` and `≤ BOOKING_ATTACHMENTS_MAX_FILE_BYTES` (default 26 214 400) when READY. |
| `storageKey` | `db:<uuid>` or `s3:<uuid>`. The prefix selects the adapter, so mixed storage works after an operator switches backends. Present only when READY. Never leaves the server (not in DTOs, webhooks or admin views). |
| `uploaderName` / `uploaderEmail` | Attendee upload: from the booking responses (name/email field) of the booker or seat attendee. Resource: event type owner (user name and email), or the team name with an empty email. Host-added (future): the session user. |
| `seatId` | Set for uploads made through a seat link or on a seated booking at seat creation. Null for resources. |
| `stagedTokenHash` | `sha256(token)` in base64url. Cleared on claim. |
| `stagedEventTypeId`, `stagedFieldName` | Must match the booking's event type and an `attachments` field present in its booking fields. |
| `pendingImportUrl` | The full URL, kept only while `IMPORTING`, for the fetcher. Cleared when the import reaches READY or FAILED. It is never logged. |
| `originalUrlDisplay` | `scheme://host/path` only (no query or fragment), shown to hosts and attendees as provenance. |

### EventTypeResource

- Maximum **5** per event type. Enforced in `EventTypeResourceService.add` inside a transaction (`count` + `create`) with an advisory lock keyed by `eventTypeId`, so concurrent uploads can't exceed 5.
- File rules are the same as for BookingAttachment.
- Not returned by any public or unauthenticated query.

### BookingAttachmentBlob

- Holds the exact bytes, never transformed (FR-003).
- Deleted before the metadata row (see the retention ordering in research R11).

### Existing entities touched

| Entity | Change |
|--------|--------|
| `Booking` | Back-relation only. Rescheduling moves attachment rows to the new booking id inside `saveBooking`'s transaction. |
| `BookingSeat` | Back-relation only. A seat reschedule moves that seat's rows. A seat cancel sets `seatCancelledAt` and `retainUntil` on them. |
| `EventType` | Back-relation `resources`. `bookingFields` JSON may contain a field of `type: "attachments"`. |
| `BookingAudit` | New action values (see above), with data schemas in `packages/features/booking-audit/lib/actions/File*AuditActionService.ts`. |
| `Feature` | Seed row `booking-attachments`. |
| `Webhook` | Subscriptions may include `BOOKING_ATTACHMENTS_CHANGED`. |
| `Task` | New internal task type `bookingAttachmentsNotify` (and `bookingAttachmentLinkImport` as a durable retry of the `waitUntil` path). No schema change. |

## Booking-form field (`bookingFields` JSON)

New `fieldTypeEnum` value: `"attachments"`. New optional field-level properties in `baseFieldSchema` (all optional,
so every existing stored config stays valid):

| Property | Type | Default | Validation |
|----------|------|---------|-----------|
| `maxFiles` | `number` | `3` | integer, 1–5 |
| `allowLinks` | `boolean` | `true` | — |

The field type is registered in `fieldTypesConfigMap` with `propsType: "attachments"` (new), `isTextType: false`
and `supportsLengthCheck: undefined`. It isn't offered in Routing Forms (out of scope, A19).

### Response shape

The request-time response (from the Booker to `/api/book/event`) looks like this:

```ts
type AttachmentsResponseInput = Array<
  | { kind: "staged"; token: string /* base64url, 43 chars */; name: string; size: number }
  | { kind: "link"; url: string /* http(s), ≤ 2048 chars */ }
>;
```

Validation (in `getBookingResponsesSchema`, which runs on both the client and the server):

- When the field is required, the array has at least one entry.
- `entries.length ≤ field.maxFiles`.
- `kind: "link"` is allowed only when `field.allowLinks !== false`.
- A URL must parse, use `http:` or `https:`, and have no credentials.
- Tokens are unique within the array.
- `name` and `size` are for display only. The server trusts only the token.

The stored form, after the claim inside the transaction, is `string[]` of file numbers (`["F-1042","F-1043"]`). Link
entries also get numbers immediately (as IMPORTING rows).

## State transitions

```text
                  stage (upload ok)
   (none) ───────────────────────────────▶ STAGED ──(24h, unclaimed)──▶ deleted
                                              │
                                              │ claim inside booking tx
                                              ▼
   link entry in booking tx ─────▶ IMPORTING ─── fetch ok ──▶ READY ◀── reuse copy / resource copy (in tx)
                                      │                         │  ▲
                                      │ fetch fails             │  │ attendee Replace (same number)
                                      ▼                         │  │
                                    FAILED ── attendee retry ───┘  │
                                      │      (new URL, before       │
                                      │       edit deadline) ───────┘ (via IMPORTING)
                                      │
     READY / FAILED ── remove (attendee own | host | admin) ─────────▶ deleted (blob, then row) + audit FILE_REMOVED
     READY / FAILED ── booking cancelled/rejected or seat cancelled ─▶ retainUntil = now+30d (read-only, hidden for cancelled seat)
     any            ── booking.endTime + 90d or retainUntil passed ─▶ deleted by retention (actor "retention")
```

Invariants:

1. `status = STAGED` ⇔ `bookingId IS NULL` ⇔ `fileNumber IS NULL`.
2. `status = READY` ⇒ `storageKey IS NOT NULL AND size > 0`.
3. `source = RESOURCE` ⇒ `addedBy = SYSTEM`, `seatId IS NULL`, and it can't be mutated by attendees.
4. On a seated booking, every `addedBy = ATTENDEE` row has `seatId IS NOT NULL`.
5. Per-seat (seated) or per-booking (non-seated) count of `addedBy = ATTENDEE` rows, excluding deleted ones, is `≤ field.maxFiles`.

## Read models (DTOs, in `packages/lib/dto/`, per `data-dto-boundaries`)

```ts
// packages/lib/dto/BookingAttachmentDto.ts
export type BookingAttachmentStatusDto = "ready" | "importing" | "failed";
export type BookingAttachmentSourceDto = "upload" | "link" | "reuse" | "resource";

export interface BookingAttachmentDto {
  number: string;               // "F-1042"
  fileName: string;
  size: number;
  declaredType: string;
  status: BookingAttachmentStatusDto;
  failureReason: string | null; // i18n key, e.g. "attachment_failure_not_shared_publicly"
  failureHttpStatus: number | null;
  source: BookingAttachmentSourceDto;
  uploaderName: string;
  uploaderEmail: string;
  seatReferenceUid: string | null; // hosts only; null for attendee viewers
  originalUrlDisplay: string | null;
  createdAt: string;            // ISO
  canReplace: boolean;          // computed for the viewer
  canRemove: boolean;
  inline: boolean;              // resolveServeDisposition(...) === "inline"
}

export interface BookingAttachmentAdminItemDto {
  number: string; fileName: string; size: number; bookingUid: string; bookingStartTime: string;
}

export interface EventTypeResourceDto {
  id: number; fileName: string; size: number; declaredType: string; createdAt: string;
}
```

DTOs exclude `storageKey`, `stagedTokenHash`, `pendingImportUrl` and blob data. Each conversion goes through a Zod
schema before it leaves the server.
