# Booking Files API Contract

This is the application contract for existing tRPC/Next.js API boundaries. Exact procedure names may follow the established router naming during implementation; payload and authorization semantics are normative.

## Upload and attach

### Create upload intent

`bookingFiles.createUpload({ eventTypeId, questionName, attendeeEmail, fileName, sizeBytes, contentType })`

- Public booking flow only, subject to existing booking rate limits and abuse controls.
- Validates question enabled, link policy, allowed file type, configured size and per-attendee count.
- Returns `{ uploadId, uploadUrl, requiredHeaders, expiresAt }`. URL is short-lived and scoped to the one private object and declared constraints.
- Never returns storage bucket or object key.

### Complete upload

`bookingFiles.completeUpload({ uploadId })`

- Verifies uploaded object's actual size/type/checksum server-side and changes state to ready; an upload cannot be completed twice for a different object.
- Returns file metadata and `F-<number>` only after the row has a booking number; while staged, returns the opaque `uploadId` and status.

### Booking confirmation

Existing booking creation procedures accept opaque upload intent IDs, remote links, and reuse numbers grouped by question and attendee/seat. Server validates ownership/email/question/count and claims/copies them atomically with booking creation. Confirmation does not await outstanding transfer or remote retrieval. Completed staged files attach immediately; in-progress uploads attach to the booking and become ready on completion. Missing required attachment intent rejects confirmation; selected but failed uploads produce a visible failure state and do not roll back a completed booking. Reuse validates the source uploader email against the destination attendee email and creates a new number.

### Submit remote link

Remote links are supplied as part of the existing booking creation payload, or through an attendee booking-file mutation for a booking that already exists.

- Available only when the question allows links and before booking start for an existing booking.
- Validates the URL with async SSRF rules during retrieval; creates a `FETCHING` entry and returns promptly. A blocked or failed retrieval yields a `FAILED` entry; booking creation remains successful.
- Does not return or persist the entire submitted URL in list/admin responses.

## Booking file operations

### List

`bookingFiles.list({ bookingUid })`

Returns `{ files: [{ number, name, sizeBytes, contentType, status, uploaderName, uploaderEmail, failureMessage?, openUrl, downloadUrl }] }` for attendee files, files from other attendees on the shared booking, and event resources. The booking link is the attendee capability. Use existing booking-link/token validation; a file number or opaque row ID alone grants no access.

### Open/download

`GET /api/booking-files/{opaqueFileId}/content?bookingUid=...&action=open|download`

- Resolve the file under the booking capability, or require authenticated organizer/assigned-host authorization.
- Stream only `READY` content. Apply safe content disposition, exact original bytes, sanitized filename, `X-Content-Type-Options: nosniff`, private/no-store caching, and authorization on every request.
- Do not redirect to a public object URL or expose object-store credentials/keys.

### Replace/remove/reuse

Attendee mutations require valid booking-link capability and `now < booking.startTime`; host removal requires authenticated organizer/assigned-host authorization. Replacement keeps the current number and only swaps the object after successful validation. Removal deletes the record/object. Reuse takes a prior `F-number`, checks normalized email equality on the source and destination attendee, copies bytes into a new object and allocates a new number.

## Event resources

Host-only event-type procedures create, list and remove current event resources. Require event-type owner authorization; max five accepted resources. Event resources are excluded from public booking-page data. Booking creation copies each current resource into independently retained booking files.

## Administrator storage metadata

Admin-only procedures list storage totals and per-booking metadata filtered by selected organizer, and delete a selected booking file. Response fields are limited to number, name, size, booking date and aggregate bytes. Admin routes never call content download and never return uploader email or object key unless separately required by the approved admin UI contract; the content bytes are never available.

## Shared validation and errors

- Enforce the instance size setting (default 25 MiB), allowlisted formats, count, lifecycle deadline and booking start-time rule on the server.
- Return established tRPC error codes for invalid input, missing/expired upload, denied booking access, unsupported type, oversized file and count limit.
- Use `ErrorWithCode` in underlying services and map to `TRPCError` at router boundaries.
- List and mutation responses do not disclose whether an unauthorized file number exists.
