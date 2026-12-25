# Data Model: Booking Attachments

Enums are mirrored as string-literal unions in DTOs (`data-dto-boundaries`).

## BookingAttachment
| Field | Type | Notes |
|---|---|---|
| id | Int PK | |
| number | Int unique, sequence | Shown as `F-<n>`; kept on replace |
| bookingId | Int? FK Booking (Cascade) | null = staged |
| stagedId | String? unique | Random token while staged |
| stagedExpiresAt | DateTime? | now+24h; staged rows only |
| bookingSeatId | Int? FK BookingSeat (Cascade) | Set for seat attendee files |
| fieldName | String? | Attachments question identifier |
| source | enum UPLOAD, LINK, REUSE, RESOURCE | |
| status | enum READY, PENDING_IMPORT, FAILED | |
| uploaderName / uploaderEmail | String | Advisory only; never grants access alone |
| uploaderUserId | Int? | Set for resources and host-added copies |
| fileName | String | Sanitised for download header on serve |
| contentType | String | Stored as supplied |
| size | Int | Bytes; > 0 |
| originalUrl | String? | Link source |
| failureStatus / failureMessage | Int? / String? | User-safe remote status/message |
| importHost / importDurationMs | String? / Int? | Metrics (FR-015/041) |
| storageBackend / storageKey | String | `db` or `s3`, key |
| sourceResourceId | Int? FK EventTypeResource (SetNull) | Unique with bookingId for idempotent delivery |
| createdAt / updatedAt | DateTime | |

Indexes: `(bookingId)`, `(bookingId, bookingSeatId)`, `(stagedExpiresAt)`, `(uploaderEmail)`, unique `(bookingId, sourceResourceId)`.

## BookingAttachmentContent
`id`, `attachmentId` (unique FK, Cascade), `data Bytes`. Only read by `DatabaseAttachmentStorage.get`.

## EventTypeResource
`id`, `eventTypeId` (FK, Cascade), `ownerUserId`, `fileName`, `contentType`, `size`, `storageBackend`, `storageKey`, `downloadCount Int @default(0)`, `createdAt`. App-enforced max 5 per event type (count check in a transaction). Its content lives in the storage backend (a `BookingAttachmentContent`-style row for `db`, keyed by `storageKey`).

## Relationship changes
- `Booking` 1—* `BookingAttachment`; `BookingSeat` 1—* `BookingAttachment`; `EventType` 1—* `EventTypeResource`.
- `WebhookTriggerEvents` gains `BOOKING_ATTACHMENTS_CHANGED`.
- `Feature` row `booking-attachments` (disabled) seeded.
- Booking `responses` gains the attachments field value (`[{ number }]` after claim).

## Validation rules
- Extension in allow-list (FR-003); declared content type consistent with the extension; size 1..max; non-empty name, path characters stripped for serving.
- Non-resource files per question per seat ≤ `maxFiles`; resources ≤5 per event type.
- Add/replace/remove/reuse by attendee: booking `startTime` > now and status in (ACCEPTED, PENDING, AWAITING_HOST); own files only (matching seat, or matching uploader email for non-seated).

## State transitions
- Staged → (claim) attached `READY` | `PENDING_IMPORT`; staged → deleted after 24 h.
- `PENDING_IMPORT` → `READY` | `FAILED` (retry = new link, which creates a new entry and removes the failed one).
- Attached → deleted by host/attendee/admin/retention/booking delete/seat cancel.
