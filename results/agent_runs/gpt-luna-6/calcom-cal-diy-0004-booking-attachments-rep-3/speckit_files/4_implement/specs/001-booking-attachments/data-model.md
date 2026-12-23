# Data Model: Booking Attachments

## AttachmentQuestion

Stored as the attachment variant in an event type's existing `bookingFields` JSON array; validated through the event type booking-field schema.

| Field | Type | Rules |
|---|---|---|
| `name` | string | Stable question key within the event type; required. |
| `label` | string | Host-defined display label; required. |
| `required` | boolean | Defaults to false. Booking validation requires at least one selected upload/link intent when true. |
| `maxFiles` | integer | 1–5; defaults to 3; enforced independently for each attendee/seat. |
| `allowLinks` | boolean | Defaults to true. Reject link submissions when false. |

The accepted extension/MIME allowlist is PDF, DOC/DOCX, XLS/XLSX, PPT/PPTX, TXT, CSV, PNG, JPEG, GIF, WebP, HEIC, SVG and ZIP. Server-side byte size is capped by the instance setting (default 25 MiB).

## StagedUpload

A private upload intent and object awaiting attachment to a booking. It has no file number until claimed by booking confirmation.

| Field | Type | Rules |
|---|---|---|
| `id` | opaque primary key | Client-safe intent ID; not sufficient authorization by itself. |
| `objectKey` | private string | Opaque object-store locator; never returned to browser. |
| `uploaderName` / `uploaderEmail` | strings | Snapshot used for later booking association and reuse checks. |
| `originalName` | string | Sanitized basename. |
| `declaredSizeBytes` / `declaredContentType` | values | Hints only; must be verified against the stored object. |
| `actualSizeBytes` / `actualContentType` / `checksum` | nullable values | Set after server-side completion checks. |
| `status` | enum (`UPLOADING`, `READY`, `FAILED`, `CLAIMED`) | Only `READY` intents can be claimed as completed; active uploads may be claimed and finish asynchronously. |
| `expiresAt` | timestamp | `createdAt + 24h` until claimed. |
| `claimedByBookingFileId` | nullable relation/reference | Set once during booking confirmation; cannot be claimed twice. |

Unclaimed staged uploads and objects are removed after 24 hours. Upload capability URLs are short-lived and scoped to one object, declared size, and content type.

## BookingFile

A booking-scoped file record, including attendee uploads and event-resource copies. Each attached row has one instance-wide number allocated by a database sequence; render it as `F-<number>`. Never use that number as authorization.

| Field | Type | Rules |
|---|---|---|
| `id` | opaque primary key | Internal API/storage relation key; not a capability. |
| `number` | integer | Unique, instance-wide, monotonically allocated when attached; immutable through replacement. |
| `bookingId` | relation to `Booking` | Required. Cascade/cleanup behavior follows file retention service. |
| `attendeeId` | nullable relation to `Attendee` | Set for attendee-submitted files, including seats; null for host-added or resource copies as appropriate. |
| `questionName` | nullable string | Attachment question key; used to enforce its count. |
| `uploaderType` | enum (`ATTENDEE`, `HOST`, `EVENT_RESOURCE`) | Identifies who supplied the file. |
| `uploaderName` / `uploaderEmail` | strings | Snapshot for the required list display and reuse email check; never inferred from later profile changes. |
| `source` | enum (`UPLOAD`, `LINK`, `REUSE`, `EVENT_RESOURCE`) | Audit/display category. |
| `originalName` | string | Sanitized basename for display and download name. |
| `sizeBytes` | integer | Exact stored byte count; within instance limit for ready files. |
| `contentType` | string | Validated allowlisted type; do not trust remote response headers alone. |
| `objectKey` | private string | Opaque object-store locator; never exposed to browser or admin API. |
| `status` | enum (`UPLOADING`, `READY`, `FETCHING`, `FAILED`) | `READY` required for download. Failed link entries retain a safe status/message. |
| `failureCode` / `failureMessage` | nullable strings | Safe, bounded diagnostics; do not expose credentials, full source URLs, response bodies or internal addresses. |
| `checksum` | nullable string | Server-calculated integrity value for upload/copy verification. |
| `createdAt` / `updatedAt` | timestamps | Lifecycle/audit fields. |
| `expiresAt` | timestamp | Booking retention deadline (90 days after end or 30 days after cancellation/rejection). |
| `stagedUploadId` | nullable relation/reference | Links the claimed upload intent until its object is finalized; not needed for links/resources. |
| `resourceSourceId` | nullable event resource relation/reference | Identifies source resource copy for support/audit; each booking gets its own number and object copy. |

### BookingFile and StagedUpload state transitions

- A staged upload changes `UPLOADING` → `READY` when upload completion and server metadata checks succeed, or to `FAILED` on transfer validation/failure.
- At confirmation, a `BookingFile` row and its instance-wide number are created for each selected intent, and the intent is claimed atomically. Confirmation does not wait for the transfer; an active transfer remains `UPLOADING` on the booking file and becomes `READY` only after successful completion.
- Unclaimed intents expire after 24 hours. A claimed intent is no longer subject to staging cleanup; the attached booking file follows booking retention.
- Link submission creates `FETCHING`; bounded retrieval finishes as `READY` or `FAILED`. Either result leaves booking creation successful.
- `READY` → `READY` on replacement, retaining `number` while metadata/object content changes after successful replacement.
- A prior file reuse creates a distinct booking file row/object copy and allocates a new number.
- Booking file deletion removes metadata and schedules/deletes its private object; no transition reactivates expired content.

## EventTypeResource

A host-owned resource file associated with an event type. It has a private object key, sanitized name, size, validated content type, uploader snapshot, checksum and creation time. An event type may have at most five current resources. Only the event type owner can add/remove resources. At booking creation, each current resource is copied to a new `BookingFile` object/row, tagged `EVENT_RESOURCE`, with a fresh file number and retention derived from that booking. Removing a resource deletes only the source resource; existing booking copies remain until their retention deadline.

## Relationships and constraints

- `EventType` 1—many `EventTypeResource`; deleting a resource owner/event type removes its current resource objects through the resource lifecycle service.
- `Booking` 1—many `BookingFile`; `Attendee` 0/1—many `BookingFile` identifies each seated attendee's files.
- `BookingFile.number` has a database uniqueness constraint backed by an instance-wide sequence.
- `BookingFile` count is validated transactionally per booking, `attendeeId`, and question key against `maxFiles`; rejected additions do not affect other seats.
- Reuse by `F-number` is allowed only when the source's normalized uploader email equals the new booking attendee email; copy the bytes and metadata to a new file record and number.
- Download/update/remove authorization resolves the row through an authorized booking context. Admin operations select metadata only and never return `objectKey` or bytes.
- File and event-resource metadata use Prisma `select` in service/repository reads. Byte streams never pass through general booking DTOs or JSON fields.
