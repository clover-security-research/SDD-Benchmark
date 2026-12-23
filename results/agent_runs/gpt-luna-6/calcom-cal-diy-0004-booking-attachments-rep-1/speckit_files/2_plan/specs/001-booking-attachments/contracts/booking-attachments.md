# Booking Attachments Interface Contract

This contract describes the browser-facing and webhook interfaces introduced by the feature. It is not a Cal.diy public programmatic API; programmatic integrations and embedded booking are excluded by FR-025. Signed-in host/owner/admin operations should use the repository's tRPC conventions where practical. Public attendee operations use App Router handlers guarded by the attendee booking link.

## Shared rules

- Every request checks the global feature flag server-side. UI hiding is not authorization.
- File number (`F-<number>`) identifies a row and is never an access credential.
- The booking UID is a bearer credential as described in the specification. Every attendee operation resolves it to the target booking and seat before acting. Host operations require organizer or assigned-host authorization.
- File content is available only for a `READY` file. Private object keys and storage-provider URLs are never returned.
- Validate names, extension, size, question capacity, start time, ownership, and status on the server. Return localized UI messages from stable error codes.
- Use `Cache-Control: private, no-store` for file content and sensitive metadata. Set `X-Content-Type-Options: nosniff`; return potentially active formats such as SVG as attachment unless isolated/sandboxed inline rendering is implemented.

## Public booking upload and claim

### Create an upload intent

`POST /api/booking-attachments/upload-intents`

Request JSON:

```json
{
  "eventTypeId": 123,
  "fieldName": "attachments"
}
```

Success returns a short-lived opaque upload intent and effective constraints:

```json
{
  "intentToken": "opaque-secret",
  "expiresAt": "2026-12-21T12:00:00Z",
  "maxFileSizeBytes": 26214400,
  "maxFiles": 3,
  "allowedExtensions": [".pdf", ".doc", ".docx"]
}
```

The actual extension response lists all extensions allowed by FR-004. Intent creation is rate-limited and validates that the event type has the Attachments question and that the feature is enabled.

### Upload bytes

`POST /api/booking-attachments/upload-intents/{intentToken}/files` with `multipart/form-data` `file` parts. Upload starts before booking submission. Enforce the byte cap while streaming and validate the filename extension on the server. Return a staged result for each accepted file:

```json
{
  "files": [
    {
      "fileNumber": "F-1042",
      "claimToken": "one-time-opaque-secret",
      "name": "resume.pdf",
      "sizeBytes": 123456,
      "status": "READY",
      "expiresAt": "2026-12-22T12:00:00Z"
    }
  ]
}
```

Tokens are returned only to the caller, stored hashed, scoped to the event/question, and expire within 24 hours. Response and logs must never contain object keys.

### Claim staged uploads during booking creation

The existing `POST /api/book/event` booking-create payload gains an optional attachment claim list associated with the configured Attachments field. Each claim contains the staged `claimToken`; attendee identity is derived from the validated booking responses, not from an uploader identity supplied in this list. Validate event/question compatibility, token state/expiry, maximum count, and per-seat capacity. A claim is one-time and bound to the created booking/seat. Required questions reject a missing answer; one or more valid staged files or allowed submitted links satisfy the answer.

## Booking Files operations

### List files

`GET /api/booking-attachments/bookings/{bookingUid}` returns files belonging to the resolved booking and seat context. Hosts receive all booking/seat files. Attendees receive the files allowed by the booking link. The response includes file number, name, nullable size/content type while pending, uploader name/email, status, failure status/message when failed, and allowed action indicators. It omits object keys, claim-token hashes, raw source URLs, and provider credentials.

### Import a share link

`POST /api/booking-attachments/bookings/{bookingUid}/links`

Request JSON:

```json
{
  "fieldName": "attachments",
  "url": "https://provider.example/share/…"
}
```

The endpoint checks attendee or host authorization, event link setting, start time, extension/size policy, and capacity. It creates a pending item and queues retrieval; the HTTP request does not wait for remote content. Retrieval returns to the booking as `READY` or `FAILED` with safe response details. A retrieval failure does not affect booking status.

### Replace, remove, and reuse

- `PUT /api/booking-attachments/bookings/{bookingUid}/{fileNumber}` replaces content while preserving the existing file number. Capacity is not incremented for a replacement.
- `DELETE /api/booking-attachments/bookings/{bookingUid}/{fileNumber}` removes the file from booking access and schedules/deletes its stored bytes safely.
- `POST /api/booking-attachments/bookings/{bookingUid}/reuse` with `{ "fileNumber": "F-1024" }` copies a prior file only if its recorded uploader email matches the current attendee email; the new copy gets a new file number.

Attendee add/replace/remove/reuse operations require a valid booking bearer link and are rejected when server time is at or after `booking.startTime`. Host removal requires organizer/assigned-host access and is governed by host permission; meeting start alone does not disable it. Return updated metadata after successful mutation.

### Open or download content

`GET /api/booking-attachments/bookings/{bookingUid}/{fileNumber}/content?disposition=inline|attachment`

Before returning bytes or redirecting to an ephemeral signed URL, authorize the booking link/seat or organizer/assigned host and confirm `READY` status. Content response streams original bytes, sets safe content headers, and does not enable shared/public caching. A file number without a booking UID and valid booking/host context receives `403` or `404` without revealing existence.

## Event resources

Event owner resource operations are signed-in:

- List current resources for an owned event type.
- Upload/add a resource under the same extension and size limits (maximum five active resources).
- Remove a resource only when the caller owns the event type.

Each new booking gets an independent file copy and new file number. Removing a resource affects future bookings and does not invalidate earlier booking copies. Assigned hosts who are not owners receive `403` for resource changes.

## Administrator storage operations

Admin routes/tRPC procedures expose:

- Instance-wide physical storage totals and reporting counts.
- Organizer-scoped totals and file metadata (file number, name, size, booking date, event type/booking association).
- A metadata-only delete mutation with confirmation and audit event.
- Read/update of the instance maximum file size.

The admin response contains no file content, content URL, or host/attendee download capability. Admin content requests remain denied unless the admin independently passes host/attendee authorization.

## Notifications and webhook payloads

Attendee/host booking and reschedule emails list each ready file's number, name, formatted size, and attendee booking-page link. The first attendee booking email links to event resources. Calendar event descriptions include file numbers/names only.

Configured booking webhook payloads for create, reschedule, and attachment change include metadata-only entries:

```json
{
  "attachments": [
    {
      "fileNumber": "F-1042",
      "name": "resume.pdf",
      "sizeBytes": 123456,
      "contentType": "application/pdf",
      "url": "https://app.example/booking/booking-uid/files/F-1042"
    }
  ]
}
```

The `url` is an attendee booking-page link governed by the booking bearer credential; it must not be a permanent object URL. Attachment changes emit a dedicated configured webhook trigger. Failed/pending entries may be included with status for operator visibility but have no content URL.

## Error semantics

| Status | Meaning |
|---|---|
| `400` | Invalid field configuration, file extension, link, or request payload. |
| `401` | Missing or invalid signed-in host/admin authentication where required. |
| `403` | Caller lacks booking-link, host, event-owner, or admin metadata permission. |
| `404` | Booking/file is unavailable in the authorized context; avoid existence leaks. |
| `409` | Expired/claimed token, capacity reached, mutation after start, or incompatible lifecycle state. |
| `413` | Configured maximum size exceeded during upload or import. |
| `202` | Link import queued; booking and file item exist while retrieval is pending. |
| `5xx` | Internal persistence/storage failure. Do not include credentials or raw provider response bodies. |
