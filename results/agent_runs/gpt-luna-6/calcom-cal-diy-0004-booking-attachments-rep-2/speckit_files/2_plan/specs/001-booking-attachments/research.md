# Research: Booking Attachments

## Storage and byte preservation

**Decision**: Store metadata in PostgreSQL and bytes in a private S3-compatible object store through a dedicated attachment storage interface. Store only opaque object keys in application records. Upload and download bytes without image processing, compression, or format conversion. Use a short-lived upload capability for staging and route reads through booking authorization before streaming from the private store.

**Rationale**: The repository has no general-purpose file persistence abstraction. `packages/ui/components/file-uploader/FileUploader.tsx` is a UI helper that reads files into memory; `packages/lib/server/avatar.ts` stores image-specific data and converts SVG to PNG. Neither meets the byte-preservation, size, or security requirements. A private S3-compatible endpoint supports hosted and self-hosted deployments without exposing public object URLs. PostgreSQL stores object metadata, not 25 MB payloads.

**Alternatives considered**: Reuse avatar persistence (transforms bytes and is image-specific); retain base64 in booking JSON (inflates database and booking payloads); expose public objects (violates booking-scoped access). These do not satisfy the requirements.

## Booking form and persistence boundaries

**Decision**: Represent the Attachments question in the existing typed `EventType.bookingFields` JSON schema and booking form path. Keep uploaded file lifecycle in normalized attachment tables rather than embedding contents or ownership in `Booking.responses`. Add a nullable contributor attendee relation and a stable question key to each booking file; seated contributors resolve through `Attendee`/`BookingSeat`.

**Rationale**: The current event configuration path validates `bookingFields` through `eventTypeBookingFields` in `packages/prisma/zod-utils.ts`, while legacy `EventTypeCustomInput` does not model uploads. Booking answers are JSON (`Booking.responses`/`customInputs`), but access checks, replacement identity, cleanup, reuse, attribution, and audit need independently queryable state. `BookingAccessService` is already the central signed-in host access helper.

**Alternatives considered**: Add attachments as a legacy custom input or store object URLs in booking responses. The former adds a new legacy input behavior without lifecycle support; the latter makes authorization, retention, group attribution, and replacement semantics fragile.

## Staging, claims, and remote links

**Decision**: Create short-lived staged-upload records with opaque, hashed claim credentials. A booking submit claims those objects only after validating event/question constraints and normalized attendee email; unclaimed staging is purged after 24 hours. Process remote links asynchronously after booking persistence, with a 60-second timeout and configured-size limit. Revalidate destination policy on every redirect, including DNS/IP resolution; persist outcome and duration. Retrieval failure changes the file status but never rolls back booking creation.

**Rationale**: The feature requires uploads before booking confirmation and explicitly says interrupted uploads must not appear on a booking. Staging separates transfer from booking transactions. Remote hosts may be private/self-hosted per the spec assumption, so policy must use existing safe destination rules and an operator-controlled allow path rather than a fixed public-host allowlist. Redirect revalidation prevents a permitted URL from forwarding a downloader to a prohibited destination.

**Alternatives considered**: Upload directly against the booking before it exists (no durable ownership/claim boundary); fetch link bytes in the booking transaction (slow external network blocks booking); treat every link as a permanent external URL (does not give a booking copy or retrieval status).

## Booking files, resources, and references

**Decision**: Use a `BookingAttachment` record per booking copy, with its auto-incrementing database ID rendered as `F-<id>`. Keep `EventTypeAttachmentResource` separate and copy the bytes into booking-scoped object keys when booking creation completes. Replacement updates the existing booking attachment record and keeps its ID; reuse and resource copies create new records and IDs. Snapshot contributor name/email and resource owner identity.

**Rationale**: A database sequence provides an instance-wide monotonic reference without a separate allocator. Separate resource and booking records let owner changes affect future bookings while existing bookings retain independent objects and retention. Copying bytes avoids one booking's deletion invalidating another booking's attachment.

**Alternatives considered**: Reuse the same resource or source-file object key across bookings (couples independent retention/deletion); use random references without numeric sequence (does not match `F-<number>`); derive references from booking-local ordering (not instance-wide).

## Authorization and administrator privacy

**Decision**: Centralize list, mutation, and content authorization in the attachment service. A booking participant uses the eligible booking/seat link; organizers and assigned hosts use their signed-in session and existing booking access rules. File number alone is never sufficient. Keep administrator metadata query and deletion procedures separate, and do not provide them a content-read operation. Stream downloads through an application route that rechecks authorization; serve with `Content-Disposition` and `X-Content-Type-Options: nosniff`.

**Rationale**: `BookingAccessService` is used by booking procedures; existing public booking links and seated references identify booking participants. A proxied content route prevents a reusable object-store URL from becoming authorization. `SVG` and other accepted files can contain active content, so download headers and content sniffing protection are needed while preserving bytes.

**Alternatives considered**: Authorize by file number or issue long-lived signed object URLs (turns a reference/link into a transferable bearer credential); make administrator listing reuse a host file query (exposes contents beyond the admin requirement).

## Retention, activity, and feature flag

**Decision**: Store `retentionAt` on booking files and schedule idempotent Tasker cleanup that rechecks current booking status and dates before deleting object bytes and metadata. Recompute timing on cancellation, rejection, completion, and reschedule. Store attachment activity with actor email snapshot and remote retrieval outcome; protect the submitted source URL as sensitive audit data and omit its query/fragment from ordinary logs and API responses. Add `booking-attachments` to `AppFlags`, seed the `Feature` row disabled for beta rollout, assign beta access through existing user/team overrides, and enable globally at general availability.

**Rationale**: Tasker supports delayed jobs and reference-based cancellation; no attachment retention system exists. Existing feature flags support global and user/team overrides. A separate activity record covers changes and link retrieval without overloading booking audit payloads. A restricted source URL record preserves the requested audit trail while avoiding accidental disclosure.

**Alternatives considered**: Delete only on booking mutation (misses abandoned bookings); infer cleanup from one static scheduled timestamp (stale after reschedules/status changes); ship UI-only gating (does not gate server routes); use `BookingAudit` for blob lifecycle state (does not replace attachment-specific metadata and retrieval outcome).

## Notifications and external contracts

**Decision**: Add attachment summaries to the shared `CalendarEventBuilder.fromBooking` data path, which feeds booking email/calendar templates, and add current file metadata to booking webhook payloads. Delay the initial email until retrieval completes or reaches its 60-second terminal timeout, with a 90-second hard delivery deadline. Define an attachment-changed webhook event using the existing webhook trigger/payload pipeline. Keep public API v2 outside this release as stated by the spec.

**Rationale**: The shared event builder avoids inconsistent create/confirm/reschedule email and calendar formatting. Booking webhook data already has a dedicated fetcher and payload builder. A bounded terminal result satisfies the email status visibility requirement without making remote retrieval a prerequisite for booking persistence.

**Alternatives considered**: Independently add attachment formatting to each template (drift across email/calendar flows); run a remote fetch inline before booking returns (blocks booking); expose attachment metadata in API v2 (out of scope).

## Repository evidence

- `packages/prisma/schema.prisma`: `EventType.bookingFields`, `Booking.responses`, `Attendee`, `BookingSeat`, `Feature`, and `UserFeatures`/`TeamFeatures`.
- `packages/features/bookings/services/BookingAccessService.ts`: existing host access helper.
- `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleSeats/`: regular and seated booking lifecycle.
- `packages/features/flags/config.ts` and `packages/features/flags/repositories/`: typed global and user/team feature checks.
- `packages/features/bookings/lib/tasker/` and `packages/features/tasker/tasks/index.ts`: booking notification and task registration paths.
- `packages/features/CalendarEventBuilder.ts`, `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, and `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts`: shared communication payload paths.
- `.specify/memory/constitution.md`: generated placeholder; no ratified principles or gates.
