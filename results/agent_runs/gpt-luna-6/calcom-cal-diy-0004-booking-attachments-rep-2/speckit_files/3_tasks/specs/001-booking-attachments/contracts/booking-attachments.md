# Booking Attachments Interface Contract

This contract describes the application-facing interface for the feature. These are proposed internal tRPC and binary-route operations; public API v2 support is out of scope.

## Shared types

```ts
type BookingAttachmentSummary = {
  reference: `F-${number}`;
  name: string;
  size: number;
  contentType: string;
  status: "PENDING_RETRIEVAL" | "AVAILABLE" | "RETRIEVAL_FAILED";
  contributor: { name: string; email: string };
  source: "UPLOAD" | "LINK" | "REUSE" | "EVENT_RESOURCE";
  openUrl: string; // application URL scoped to the eligible booking link
  downloadUrl: string; // application URL scoped to the eligible booking link
};

type StagedUpload = {
  uploadId: string;
  uploadToken: string; // short-lived capability; do not log or persist in plaintext
  uploadUrl: string; // short-lived private object upload target
  expiresAt: string;
};
```

`openUrl` and `downloadUrl` must resolve through an application authorization route and must not expose the storage object key or a long-lived public URL. File reference by itself grants no access.

## Attendee booking flow

1. `bookingAttachments.stageUpload` accepts `{ eventTypeId, questionKey, attendeeEmail, fileName, contentType, size }` and returns `StagedUpload`. It validates the feature flag, question, extension, nonempty size, and configured max before issuing a short-lived upload capability.
2. The browser uploads the raw file bytes to `uploadUrl` and calls `bookingAttachments.finalizeUpload` with `{ uploadId, uploadToken }`. Finalization verifies object existence, byte count, and optional checksum.
3. Booking submission includes `{ uploadId, uploadToken }[]` in the attachment answer for each attendee/seat. The booking service claims each stage atomically after validating event/question limits and the attendee email. A failed claim rejects the invalid attachment answer; it must not attach another attendee's staged object.
4. When links are allowed, the booking answer may include `{ url }[]`. The backend records a pending booking attachment, queues bounded retrieval, and completes the booking independently of remote retrieval success. Links are rejected by validation when `allowLinks` is false.

No incomplete stage is included in booking list responses. Expired stages cannot be claimed.

## Booking file operations

| Operation | Input | Result | Authorization |
|---|---|---|---|
| `bookingAttachments.list` | `bookingUid`, optional `seatUid` | Ordered `BookingAttachmentSummary[]` | Eligible booking-link participant or signed-in organizer/assigned host |
| `bookingAttachments.replace` | `bookingUid`, optional `seatUid`, `reference`, staged upload capability | Updated summary; same reference | Contributor participant before start time, within question limit; host may replace only if permitted by server policy |
| `bookingAttachments.remove` | `bookingUid`, optional `seatUid`, `reference` | `{ removed: true }` | Contributor before start time or authorized organizer/assigned host |
| `bookingAttachments.reuse` | `bookingUid`, optional `seatUid`, `reference`, `attendeeEmail` | New summary with new reference | Current participant; source email must match normalized booking attendee email |
| `GET /api/booking-attachments/{bookingUid}/{reference}` | Optional seat authorization context; `download=1` selects attachment disposition | Raw bytes and safe content headers | Same participant/host check as list; ID alone is insufficient |

For every operation, resolve the booking and authorization before returning whether a file reference exists. Return a not-found style response for an unauthorized or cross-booking reference to avoid disclosing metadata. Host authorization is checked with the existing booking access rules. Participant access uses the eligible booking or seat link rules already used by booking pages.

## Event type resources

| Operation | Input | Result | Authorization |
|---|---|---|---|
| `eventTypes.attachments.listResources` | `eventTypeId` | Resource metadata, no object key | Event type owner/update permission |
| `eventTypes.attachments.addResource` | `eventTypeId`, staged upload capability | Resource metadata | Event type owner/update permission; at most five active resources |
| `eventTypes.attachments.removeResource` | `eventTypeId`, `resourceId` | `{ removed: true }` | Event type owner/update permission |

Resource management has no public booking-link operations. Existing booking copies are not changed by resource removal.

## Administrator storage operations

| Operation | Input | Result | Authorization |
|---|---|---|---|
| `admin.attachments.getUserStorage` | `userId`, cursor/page | `{ totalBytes, files: [{ reference, name, size, bookingDate, bookingUid }] }` | Instance administrator |
| `admin.attachments.delete` | `reference` | `{ deleted: true }` | Instance administrator |

Admin responses omit `objectKey`, source URLs, file content, and content links. Deletion is metadata/object cleanup only and does not create content-read privilege.

## Booking communications

Booking-created, booking-rescheduled, and attachment-changed webhook payloads add `attachments: BookingAttachmentSummary[]` fields `{ reference, name, size, contentType, status, openUrl }`. Attendee and host email templates list reference, name, size, and a booking-scoped open link. Calendar descriptions include reference and name only. Reschedule email uses the current booking attachment list. Attachment-changed notifications are emitted after the database/object state commits.

## Error behavior

- Invalid extension, empty file, over-limit size/count, or disallowed link: field-level validation error; no booking file is created.
- Expired/invalid staging capability: reject claim and leave booking file set unchanged.
- Remote link failure or timeout: booking succeeds; file summary reports `RETRIEVAL_FAILED` and a sanitized corrective message; activity records result and duration.
- Unauthorized booking, host, seat, or admin request: deny without revealing file existence or metadata.
- Storage failure during upload finalization: mark staging failed and keep it eligible for expiry cleanup; never expose it in booking results.
