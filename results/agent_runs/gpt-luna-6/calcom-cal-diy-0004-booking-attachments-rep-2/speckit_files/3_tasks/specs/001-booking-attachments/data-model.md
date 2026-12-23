# Data Model: Booking Attachments

This is the proposed persistence model. Attachment bytes live in private object storage; PostgreSQL contains metadata, opaque object keys, authorization relations, and lifecycle state.

## Attachment question

Stored as a typed member of `EventType.bookingFields` and validated with the existing booking-fields schema.

| Field | Type | Rules |
|---|---|---|
| `key` | string | Stable field key used by booking files |
| `type` | literal `attachments` | Added to the booking field union |
| `label` | string | Event owner supplied |
| `required` | boolean | Whether at least one valid file is required |
| `maxFiles` | integer | 1–5; default 3 |
| `allowLinks` | boolean | Default true |

Multiple attachment fields may be configured on an event type. Each field has its own file-count limit and stable question key. File limits apply per attendee/seat for seated events.

## Staged upload

| Field | Type | Rules |
|---|---|---|
| `id` | integer/opaque ID | Internal identifier; no public `F-` reference |
| `claimTokenHash` | string | Hash of high-entropy token; raw capability returned only to the uploader |
| `objectKey` | string | Private opaque key; not a user-provided path |
| `originalName` | string | Sanitized display name, with original bytes retained |
| `contentType` | string | Supplied value, validated/normalized for safe response headers |
| `byteSize` | integer | Greater than zero and at or below configured max (default 25 MiB) |
| `checksum` | string | Optional transfer integrity digest |
| `bookingEmail` | string | Normalized attendee email binding for claim/reuse validation |
| `eventTypeId`, `questionKey` | integer/string | Binds staging to event and question constraints |
| `status` | enum | `PENDING`, `CLAIMED`, `EXPIRED`, `FAILED` |
| `expiresAt` | timestamp | At most 24 hours after creation |
| `createdAt` | timestamp | Creation time |

An unclaimed record is never visible in a booking file list. Finalization verifies the private object exists and its byte size matches before it can be claimed. Expiry cleanup deletes the object and row idempotently.

## Booking attachment

One row describes one file copy associated with a booking. Its database ID is rendered as the instance-wide reference `F-<id>`; IDs are never reused. Replacing content updates the row and preserves the ID. Reuse and event-resource copying create a new row and ID.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key and source of the `F-<id>` reference |
| `bookingId` | integer | Required booking relation; cascades with booking deletion |
| `objectKey` | string | Private immutable object key for this booking copy |
| `questionKey` | string? | Attachment question key; null for event resources |
| `contributorAttendeeId` | integer? | Attendee/seat submitter; null for event resources |
| `contributorName`, `contributorEmail` | string | Snapshot for stable display and reuse email matching |
| `sourceResourceId` | integer? | Event resource copied into this booking |
| `originalName` | string | Sanitized display filename |
| `byteSize` | integer | Exact stored byte length |
| `contentType` | string | Supplied or source-reported type |
| `origin` | enum | `UPLOAD`, `LINK`, `REUSE`, `EVENT_RESOURCE` |
| `status` | enum | `PENDING_RETRIEVAL`, `AVAILABLE`, `RETRIEVAL_FAILED`, `REMOVED`, `EXPIRED` |
| `retrievalMessage` | string? | Sanitized status/message safe to show the contributor |
| `createdAt`, `updatedAt` | timestamp | Lifecycle timestamps |
| `retentionAt` | timestamp? | Booking deletion time; recomputed after state/schedule changes |
| `deletedAt` | timestamp? | Soft-delete/audit marker; object bytes are removed on delete |

**Relations and indexes**: index by `bookingId`, `contributorAttendeeId`, and `retentionAt`; unique key is the primary key. `contributorAttendeeId` points to the `Attendee`, allowing seated uploads to map to a `BookingSeat`. Event-resource copies snapshot the event type owner's name/email. A replacement swaps object keys and metadata atomically while retaining the existing row ID; old bytes are deleted after commit.

**Validation/state rules**:

- Accept only the extensions in FR-002, case-insensitively; reject empty files and sizes outside `1..configuredMaxBytes`.
- A required question must have at least one successfully staged upload or valid remote-link attempt when the booking is submitted.
- Claim validates event type, question key, expiry, claim token, normalized attendee email, count limit, and booking/seat association.
- A link retrieval failure remains a booking attachment in `RETRIEVAL_FAILED` state with no content object; its reference and status can be shown to the contributor and host.
- Attendees can mutate only before `Booking.startTime`; authorized hosts can remove through booking access.
- Retention is 90 days after booking end for completed/accepted bookings and 30 days after cancellation or rejection. A reschedule or status update refreshes the scheduled delete time.

## Event type attachment resource

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `eventTypeId` | integer | Required event type relation |
| `ownerUserId` | integer | Owner identity at upload time |
| `objectKey` | string | Private object key; resource object is independent of booking copies |
| `originalName`, `contentType`, `byteSize` | string/string/integer | Same filename/type/size validation as booking uploads |
| `createdAt`, `updatedAt` | timestamp | Audit and ordering |

At most five active resources per event type. Management requires event type owner/update permission. Booking creation copies each active resource into a new `BookingAttachment` row and object key. Removing a resource affects future bookings only; existing booking copies remain until their own retention expires.

## Attachment activity

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key |
| `bookingId` | integer? | Null for event-resource-only activity |
| `bookingAttachmentId` | integer? | Associated file if one exists |
| `eventResourceId` | integer? | Associated resource if applicable |
| `actorEmail` | string | Snapshot for attendee, host, or owner actions |
| `action` | enum | `ADD`, `REPLACE`, `REMOVE`, `REUSE`, `RESOURCE_ADD`, `RESOURCE_REMOVE`, `LINK_RETRIEVAL` |
| `sourceUrlEncrypted` | string? | Encrypted source URL for link retrieval; ordinary logs and API payloads omit query/fragment and never disclose stored ciphertext |
| `resultStatus` | string? | Retrieval status/failure code |
| `durationMs` | integer? | Link-retrieval duration |
| `createdAt` | timestamp | Activity time |

Use `packages/lib/crypto/keyring.ts` for source URL encryption with versioned envelope/AAD. Activity is written by attachment services, not repositories. Do not include raw source URLs in regular application logs.

## Feature flag

Add `booking-attachments: boolean` to `AppFlags`, seed a `Feature` record, and use user/team overrides for beta partners. Feature-flag checks gate UI, tRPC procedures, and binary routes. The global feature row is enabled at general availability; an operator-level file-size setting controls the maximum and is not encoded into the flag.
