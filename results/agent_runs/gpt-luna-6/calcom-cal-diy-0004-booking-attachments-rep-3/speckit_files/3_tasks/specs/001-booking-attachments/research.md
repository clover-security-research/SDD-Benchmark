# Research: Booking Attachments

## Storage and transfer

**Decision**: Store exact file bytes in a private S3-compatible object store behind a server-only storage adapter. Keep only object references and validated metadata in PostgreSQL. Use an upload intent plus a short-lived presigned upload capability so transfer starts on selection and booking confirmation can accept completed and in-progress upload intents without waiting. Keep object keys private. Use a periodic cleanup job for unclaimed staging objects.

**Rationale**: The repository has no general file/object storage service. `packages/ui/components/file-uploader/FileUploader.tsx` reads a file into a browser data URL and performs client-side validation only; it does not persist or upload data. `packages/lib/server/avatar.ts` writes transformed image data to the avatar table and is image-specific. S3 configuration in the repository is specific to Daily recordings. Streaming/presigned object storage avoids storing up to 25 MiB file bodies in PostgreSQL and avoids base64 memory expansion.

**Alternatives considered**: Reusing the generic FileUploader as persistence was rejected because it does not upload. Reusing avatar storage was rejected because it transforms images and has an image-specific schema. PostgreSQL byte storage was rejected for large binary payloads, database backups, and database growth. A public bucket was rejected because file-number-only access must not grant access.

## Booking questions, persistence and seated attendees

**Decision**: Add an attachment question variant to the existing `EventType.bookingFields` Zod/type/form-builder flow. Keep upload state and attached-file metadata in dedicated relational records; link each file to its booking and, on seated events, its `Attendee`/`BookingSeat` owner. Create file records only through feature services and use selected Prisma queries.

**Rationale**: Event questions are already stored in `EventType.bookingFields` and validated through `packages/prisma/zod-utils.ts` and `packages/features/bookings/lib/getBookingResponsesSchema.ts`. Booking-wide answers live in JSON (`Booking.responses`); per-seat data is `BookingSeat.data`. These do not provide reliable binary/file lifecycle, retention, replacement, or per-attendee count enforcement. Seated attendee identity is modeled by `Attendee` and `BookingSeat`.

**Alternatives considered**: Persisting file metadata/URLs in booking response JSON or seat JSON was rejected because it weakens relational authorization, cleanup and per-seat limit enforcement. A separate custom question system was rejected because it would diverge from current event form schema and editing flows.

## Booking access and file endpoints

**Decision**: Treat the booking link as the attendee capability for list/open/download/change operations; require a signed-in organizer/assigned-host authorization for host operations. Every endpoint resolves a file through its booking context before issuing a short-lived object operation or streaming content. A file number is display/reference data only and never a lookup credential. Administrator operations return metadata and deletion controls only.

**Rationale**: Existing booking detail flows are in `packages/features/bookings/services/BookingAccessService.ts` and the viewer booking routers. `BookingAccessService` delegates some checks to permission methods that are stubs in this checkout; the new file service must use and verify the real booking-link/assigned-host access path instead of trusting a stub. Keeping object keys server-side prevents storage URLs from becoming public file identifiers.

**Alternatives considered**: Direct public object URLs or file-number-only lookups were rejected because they bypass booking authorization. Making administrators use participant download APIs was rejected because the specification expressly denies administrators access to file bytes.

## Remote links and SSRF

**Decision**: Fetch remote links asynchronously after booking creation, with a bounded server-side HTTP client. Use `validateUrlForSSRF` from `packages/lib/ssrfProtection.ts` before every request and for every redirect target; do not auto-follow redirects without revalidation. Restrict protocols, redirect count, response bytes, and time. Reject unsafe destinations. Store remote fetch status and safe failure details on the booking file entry; do not fail booking creation if retrieval fails. Implement provider-specific URL normalization/download handling for Google Drive, Dropbox, OneDrive and Box while passing all resulting destinations through the same safety checks.

**Rationale**: `validateUrlForSSRF` performs asynchronous DNS checks and the repository already applies it to server-side URL fetches (for example, `apps/web/app/api/logo/route.ts`). The helper validates one URL but does not itself perform a safe redirect-following fetch. Synchronous Zod URL checks do not protect a network fetch from DNS resolution concerns. Capping transfers ensures a hostile or huge remote response cannot bypass the configured size limit.

**Alternatives considered**: Relying on the browser to fetch links was rejected because the server must persist a copy and enforce URL rules. Automatic redirect-following without validating each hop was rejected because it can reach private or metadata endpoints. Trusting provider MIME headers or preview pages was rejected because a sharing URL may return HTML rather than file bytes.

## Booking communications and retention

**Decision**: Extend existing booking event/email/calendar/webhook builders. List file numbers, names, sizes and attendee-accessible links in booking emails; include only number and name in calendar descriptions. Add file metadata and attendee link to booking-created/rescheduled and attachment-changed webhooks. Use tasker/Trigger.dev jobs for 24-hour staging cleanup and 90-day-after-end / 30-day-after-cancel-or-reject booking-file cleanup. Copy event resources into independently retained booking objects at booking creation.

**Rationale**: `CalendarEventBuilder`, `BookingEmailAndSmsTaskService`, and `BookingPayloadBuilder` are current integration points. Booking create/reschedule orchestration already emits webhook events. Independent copies ensure removing a resource from an event type does not remove files from existing bookings. Scheduled cleanup matches the existing tasker architecture and retention rules.

**Alternatives considered**: Sending calendar file attachments/links was rejected by the spec. Synchronously cleaning storage during every booking mutation was rejected because retention is time-based and asynchronous storage failures need retryable cleanup. Referencing a mutable event resource object from bookings was rejected because later resource removal must not affect existing bookings.

## Repository evidence

- `packages/prisma/schema.prisma`: `EventType.bookingFields`, `Booking`, `Attendee`, and `BookingSeat` are existing persistence anchors.
- `packages/features/bookings/lib/getBookingResponsesSchema.ts` and `packages/prisma/zod-utils.ts`: booking-question validation.
- `packages/features/bookings/services/BookingAccessService.ts`: current booking/host access service; verify real access checks when integrating.
- `packages/features/CalendarEventBuilder.ts`, `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`, and `packages/features/webhooks/lib/factory/versioned/v2021-10-20/BookingPayloadBuilder.ts`: notification integration points.
- `packages/lib/ssrfProtection.ts` and `apps/web/app/api/logo/route.ts`: URL safety implementation and server-side use.
- `packages/ui/components/file-uploader/FileUploader.tsx` and `packages/lib/server/avatar.ts`: existing UI picker and image persistence, neither a general file store.
