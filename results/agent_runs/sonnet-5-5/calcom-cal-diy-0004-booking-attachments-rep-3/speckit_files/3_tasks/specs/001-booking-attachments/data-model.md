# Data Model: Booking Attachments

Prisma additions (additive migration). Field names are the design target; tasks finalize exact syntax.

## BookingAttachment
| Field | Type | Notes |
|---|---|---|
| id | String (cuid) PK | internal; also used as the opaque **stagedId** while `bookingId` is null |
| number | Int `@unique @default(autoincrement())` | instance-wide `F-<n>` (FR-007) |
| bookingId | Int? → Booking (onDelete Cascade) | null while staged |
| seatReferenceUid | String? | links seat-uploaded files to a seat (seated events) |
| source | enum `UPLOAD \| LINK \| REUSE \| RESOURCE` | |
| status | enum `READY \| PENDING_IMPORT \| FAILED` | |
| sourceUrl | String? | original link (not shown to non-hosts) |
| failureReason | enum? `HTTP_STATUS \| TIMEOUT \| TOO_LARGE \| BLOCKED_HOST \| UNSUPPORTED_TYPE \| HTML_PAGE \| NETWORK` | |
| failureStatusCode | Int? | remote status only |
| uploaderName / uploaderEmail | String | email distinguishes seat ownership; for resources = event type owner |
| fileName | String | sanitized display name |
| originalFileName | String? | kept only where safe |
| contentType | String | as supplied (FR-004) |
| sizeBytes | Int | |
| reusedFromId | Int? | provenance for REUSE |
| stagedUntil | DateTime? | now+24h while staged; null once claimed |
| createdAt / updatedAt | DateTime | |

Indexes: `(bookingId)`, `(uploaderEmail)`, `(stagedUntil)`, `(status)`.
Relationship: 1:1 `BookingAttachmentContent`; N:1 Booking.

## BookingAttachmentContent
| Field | Type | Notes |
|---|---|---|
| attachmentId | String PK/FK → BookingAttachment (Cascade) | |
| bytes | Bytes? | present for database driver |
| storageKey | String? | present for S3 driver |
| checksumSha256 | String | for SC-002 verification |

Never selected by any list/DTO query; only `findContentByAttachmentId` reads it.

## EventTypeResource
| Field | Type | Notes |
|---|---|---|
| id | String PK | |
| eventTypeId | Int → EventType (Cascade) | max 5 enforced in service in a transaction |
| fileName, contentType, sizeBytes | | |
| content | bytes/storageKey (same content table pattern via `BookingAttachmentContent`-style `EventTypeResourceContent`) | |
| createdAt | DateTime | |

On booking creation each resource is copied into a new `BookingAttachment` (`source=RESOURCE`, new number,
uploader = event type owner). Copy duplicates content (or storage object) so later resource removal does not affect
bookings.

## Enum extensions
- `WebhookTriggerEvents`: `BOOKING_ATTACHMENTS_CHANGED`
- `BookingAuditAction`: `FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED`, `FILE_REUSED`
- `Feature` seed row: slug `booking-attachments`, type `OPERATIONAL`, `enabled=false`

## Booking form field (stored in `EventType.bookingFields` JSON, no migration)
`type: "attachments"`, `label`, `required`, `maxFiles` (1–5, default 3), `allowLinks` (default true).
Response value: `{ stagedIds: string[]; links: string[]; reuse: { number: number; bookingUid: string }[] }`.

## Validation rules
- Extension allowlist (FR-003): pdf, doc, docx, xls, xlsx, ppt, pptx, txt, csv, png, jpg, jpeg, gif, webp, heic, svg, zip.
- Size ≤ `BOOKING_ATTACHMENTS_MAX_FILE_BYTES` (default 26214400).
- Name sanitizing: strip path separators/control chars/CR-LF/`"`, collapse whitespace, cap 150 chars preserving extension.
- Count: per booking (per seat when seated) ≤ field `maxFiles`; resources do not count toward the limit.
- Staged claim: once only, before `stagedUntil`.

## State transitions
```
staged(UPLOAD) --claim--> READY (on booking)
link added --> PENDING_IMPORT --ok--> READY
                              --fail--> FAILED (removable; user may add corrected link)
READY --replace--> READY (same number, new bytes)
READY --remove/admin delete/retention--> deleted (row + content)
```

## Retention
- staged: `stagedUntil < now`
- booking end + 90 days; CANCELLED/REJECTED + 30 days (booking `updatedAt`)
- resources: kept until owner removes
