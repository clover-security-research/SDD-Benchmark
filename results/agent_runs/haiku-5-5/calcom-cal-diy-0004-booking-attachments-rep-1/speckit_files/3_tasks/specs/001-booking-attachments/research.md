# Research: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

No clarification was possible, so each open technical question below was decided here. Each decision lists what was chosen, why, and what was rejected. Items marked **Sign-off** need a maintainer's confirmation before the related PR merges.

Repository facts that shaped these decisions were checked in the codebase:
- Booking form field types are defined in `packages/prisma/zod-utils.ts` (the `fieldTypeEnum` list) and configured in `packages/features/form-builder/fieldTypes.ts`.
- Booking response validation lives in `packages/features/bookings/lib/getBookingResponsesSchema.ts`.
- Webhook URLs are validated with `packages/lib/zod/ssrfSafeUrl.ts`, which calls `validateUrlForSSRFSync` in `packages/lib/ssrfProtection.ts`.
- The Tasker pattern is implemented in `packages/features/calendars/lib/tasker/` and `packages/features/webhooks/lib/tasker/`.
- Feature flags are stored in the `Feature` model (`packages/prisma/schema.prisma`).
- The booking audit service is in `packages/features/booking-audit/`.
- The admin user edit page is `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx`.
- No existing binary-file storage exists in the repo. `Bytes` is not used in `schema.prisma`, so this is a new capability.

---

## R1. Storage backend

**Decision**: Store file bytes in PostgreSQL `Bytes` columns (`BookingFile.bytes`, `BookingFileStagedUpload.bytes`, `EventTypeResource.bytes`) by default. Put all byte access behind a `BookingFileStorage` interface. Only `DatabaseBookingFileStorage` is implemented in this plan.

**Rationale**: Spec FR-042 makes the default the application database, and this needs no new service, credentials, or dependency. Backups, transactions, and deletes stay consistent with the booking rows. The interface keeps the S3-compatible option open for later.

**Alternatives considered**:
- *Object storage (S3-compatible) now*: adds a dependency and credentials, which the repo's "ask first" rule requires approval for. Deferred.
- *Local filesystem*: breaks across multiple app containers and complicates backups and retention. Rejected.
- *Base64 in JSON columns*: inflates size by about 33% and has no advantage over `Bytes`. Rejected.

**Risk**: a 25 MB file is read into memory on download. This is acceptable at the default cap, and the plan sets a threshold (for example, a total instance cap of 10 GiB, see R2) at which object storage becomes the recommended backend.

---

## R2. Operator settings and default limits

**Decision**: Operator configuration is read from environment variables with these names and defaults:

| Variable | Default | Meaning |
|----------|---------|---------|
| `BOOKING_ATTACHMENTS_MAX_FILE_BYTES` | `26214400` (25 MB) | Per-file size limit (FR-004) |
| `BOOKING_ATTACHMENTS_STORAGE_BACKEND` | `database` | Only `database` is valid in this release (FR-042) |
| `BOOKING_ATTACHMENTS_MAX_TOTAL_BYTES` | `10737418240` (10 GiB) | Instance-wide total cap; new uploads are refused above it (spec assumption on abuse limits) |
| `BOOKING_ATTACHMENTS_STAGE_RATE_LIMIT` | `30` per 10 minutes per IP | Rate limit on staging requests |

Fixed values from the spec (not configurable in this release): staged expiry 24 h, link fetch 60 s and 25 MB, email wait 90 s, retention 90 days after booking end and 30 days after cancel or reject.

**Rationale**: The spec leaves these values to planning (spec Assumptions, Operator settings). Env variables match how the repo configures operators. The 10 GiB cap bounds the DB-backend risk in R1.

**Alternatives considered**: admin-UI settings, rejected because they add a settings surface and a migration for values operators set once. Per-user quotas are out of scope per the spec.

**Sign-off**: the default total cap and stage rate limit are judgment calls. Operations should confirm them.

---

## R3. Upload transport

**Decision**: Stage uploads with a multipart `POST` to an App Router route handler (`apps/web/app/api/booking-attachments/staged/route.ts`). The response returns an opaque staged token and metadata. Confirm sends only tokens. Client progress uses `XMLHttpRequest` upload events.

**Rationale**: Binary multipart bodies up to 25 MB are a poor fit for tRPC JSON. A route handler gives streaming, a clean size check before buffering, and a direct progress signal. The booking form submits JSON, so the staged tokens carry the files without re-upload (FR-007, SC-006).

**Alternatives considered**: a tRPC mutation with base64 content, rejected for size overhead and body limits. A presigned object-storage URL, deferred with R1.

---

## R4. Share-link fetching and SSRF

**Decision**:
1. At submit, validate the URL with `validateUrlForSSRFSync` (the same rules that apply to webhook subscriber URLs, FR-011).
2. At fetch time, resolve the hostname and validate the resolved addresses with the async validator (the variant noted in `ssrfProtection.ts`). Do this before the first request and on each redirect hop.
3. Follow redirects manually: maximum 5 hops, each hop re-validated per step 2.
4. Reject responses whose `content-type` is `text/html` (or sniffed as HTML). Enforce 60 s and 25 MB while streaming.
5. Normalise known share hosts to direct-download form (Google Drive, Dropbox, OneDrive, Box) in an isolated module with unit tests for each provider pattern.

**Rationale**: FR-011 requires webhook URL parity, so instances can reach their own servers. The sync validator alone does not stop DNS rebinding (its own comment says so), so the fetch path adds resolution-time checks. The spec makes "private-network addresses allowed or not" a security-review decision. The plan keeps webhook parity as written and records the residual risk.

**Residual risk**: resolution-time checks narrow the DNS-rebinding window but do not remove it, because Node's `fetch` connects by hostname. Closing it fully needs a pinned-IP connector. **Sign-off**: the security review must confirm both the private-network policy and whether a pinned-IP connector is required before GA.

**Alternatives considered**: a stricter public-only policy, rejected because it contradicts FR-011 as written. Trusting the sync validator only, rejected for the rebinding gap.

---

## R5. Asynchronous link imports and the 90-second email gate

**Decision**: Booking creation (`handleNewBooking`) inserts a `BookingFile` row per link with `status = PENDING_FETCH` and enqueues one import task per link through the Tasker (`BookingAttachmentsTasker`, with a `SyncTasker` fallback when `ENABLE_ASYNC_TASKER=false`). Booking emails wait for two conditions, whichever comes first:
- no `PENDING_FETCH` rows remain on the booking, or
- a deadline task scheduled 90 seconds after creation fires.

On the deadline, the email goes out with the files that are ready, and any pending entries keep their status and appear in the next notification.

**Rationale**: Booking creation must not depend on remote servers (FR-013). The Tasker pattern (`schemaTask`, queue, retry, `outOfMemory` config) is the repo standard (`patterns-trigger-dev.md`). The sync fallback keeps local development working.

**Sync fallback behaviour**: imports run inline with a combined 90 s budget (`Promise.race`), then emails send. This keeps the email rule without a worker.

**Alternatives considered**: fetching inside the booking transaction, rejected because it holds the transaction open for up to 60 s per link. A cron-only sweeper for the deadline, rejected because it adds up to a minute of latency to every email. The deadline task is still backed by a cron sweep (`apps/web/app/api/cron/booking-attachments-pending-emails/route.ts`) as a safety net if a delayed task is lost.

---

## R6. Serving files safely

**Decision**: Serve every file from `GET /api/booking-attachments/files/[publicId]` with these response headers:
- `Content-Type`: the stored type, except `text/html` and unknown types become `application/octet-stream`.
- `Content-Disposition`: `inline` only for the types the user asked to open (PDF, images, SVG, text, CSV); `attachment` for everything else and for all HTML. Filename is RFC 5987 encoded and keeps the extension (spec edge case on names).
- `Content-Security-Policy: sandbox; default-src 'none'`. This blocks script execution in SVG and other displayed content, and sandboxing without `allow-same-origin` denies access to the app's session cookies (FR-020).
- `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer` (the URL contains the booking uid), `Cache-Control: private, no-store`.

**Rationale**: Serving user content from the app origin is the main XSS risk. The sandbox CSP and forced attachment for HTML meet FR-020 and the spec edge cases without a second domain.

**Alternatives considered**: a cookieless separate origin (for example `files.<domain>`). It is stronger isolation but needs operator DNS and TLS. Recorded as a hardening follow-up, not in this plan.

---

## R7. Access control

**Decision**:
- **Hosts and organizer** (FR-026): signed-in session. Allowed when the user is the booking organizer or is assigned to the booking's event type. Reuse the existing booking access helpers in `packages/features/bookings`.
- **Attendees** (FR-018): non-seated bookings are scoped by the booking uid. Seated bookings are scoped by the seat's `referenceUid` (`BookingSeat.referenceUid`) and return only that seat's files plus the event type's resources.
- **Admins** (FR-039): no route returns file contents to an admin role. Admin routes return metadata and a delete action only.
- **Opaque IDs**: `publicId` is a random 128-bit value. The file number (`F-<n>`) never appears in a URL that opens content (FR-019).
- **Uniform refusals** (FR-025): unknown file, other-booking file, and email mismatch all return the same error body and status.

**Rationale**: Matches the spec's link-as-credential model (Assumptions, "Attendee identity"). Scoping the seat link by `referenceUid` prevents cross-seat reads (SC-008).

**Alternatives considered**: separate per-attendee tokens, rejected as a larger model change than the spec requires.

---

## R8. Retention implementation

**Decision**: Store `retainUntil` on each `BookingFile`. Recompute it on:
- booking create: `endTime + 90 days`,
- reschedule: `newEndTime + 90 days`,
- cancel or reject: `now + 30 days`.

A daily cron (`apps/web/app/api/cron/booking-attachments-retention/route.ts`) deletes `BookingFile` rows where `retainUntil < now`, and `BookingFileStagedUpload` rows where `expiresAt < now`. The cron is protected like other cron routes in the repo.

**Rationale**: An indexed column keeps the daily sweep a single range query. Computing retention at query time would need a join to `Booking` on every sweep.

**Alternatives considered**: deriving retention from `Booking` at sweep time, rejected because cancel timestamps are not stored on `Booking` and the join is slower. Per-occurrence copies (recurring bookings) keep their own `retainUntil` by construction.

---

## R9. File numbers

**Decision**: `BookingFile.fileNumber` is an `Int` with `@default(autoincrement())` and `@unique`. It is displayed as `F-<n>`. Postgres sequences are never reused, which meets FR-015.

**Rationale**: One instance-wide sequence with no extra service. Human-readable numbers are required by the spec.

**Alternatives considered**: UUIDs, rejected because people cite file numbers in conversation. A separate counter table, rejected as needless.

---

## R10. Feature flag

**Decision**: Seed `booking-attachments` in the `Feature` table with `enabled = false` and `type = OPERATIONAL`, using a migration with `ON CONFLICT ("slug") DO NOTHING`, following `agents/rules/data-prisma-feature-flags.md`. Read the flag through the existing feature repository via DI.

**Rationale**: FR-041 requires admin-toggled flags, off by default. OPERATIONAL is the repo's pattern for this type of gate.

**Flag-off behaviour**: hide the question and the Resources tab, refuse new uploads, and leave existing files on their retention schedule (spec edge case). Nothing is deleted when the flag turns off.

---

## R11. Calendar output

**Decision**: The calendar event description lists `F-<n>` and file names only, with no links (FR-034). Files are not uploaded to Google or Microsoft calendars. The text is produced in the calendar event builder (`packages/lib/CalendarService.ts` and the calendar event construction path). The description builder is covered by unit tests.

**Rationale**: Spec Open question 4 and FR-034. Links would expose booking URLs to other meeting participants.

---

## R12. Webhooks

**Decision**:
- Add an `attachments` array to the booking-created and booking-rescheduled payloads (`BookingPayloadBuilder`, `v2021-10-20`). The array holds `fileNumber`, `name`, `sizeBytes`, `contentType`, and `url`.
- Add the enum value `BOOKING_ATTACHMENTS_CHANGED` to `WebhookTriggerEvents`, with a migration.
- Fire it from the attachment service on add, replace, and remove, through the existing `WebhookProducerService` path.
- Reuse the existing signing in `sendPayload.ts`.

**Rationale**: The payload change is additive, so it meets `api-no-breaking-changes`. Reusing the existing producer and signer avoids new delivery code.

---

## R13. Booking history and audit

**Decision**: Record add, replace, remove, reuse, and admin delete through the existing booking audit registry (`packages/features/booking-audit/lib/service/BookingAuditActionServiceRegistry.ts`), with the actor's email as the actor (FR-037).

**Rationale**: The audit system already covers booking changes and their actor. A separate log would duplicate it.

---

## R14. Reuse by file number

**Decision**: The reuse procedure looks up the source file by `fileNumber`, requires `status = READY`, and compares the normalised email (trimmed, lowercased) with the source's `uploaderEmail`. Only when both checks pass does it copy the bytes into a new `BookingFile` with a new number and `source = REUSED`. Otherwise it returns the uniform refusal from R7. The procedure shares the stage rate limiter.

**Rationale**: Matches FR-024 and FR-025 and the spec's accepted reuse check. Sharing the rate limiter bounds guessing (spec Assumptions, "Reuse check").

---

## Resolved unknowns summary

| Unknown | Resolution |
|---------|------------|
| Storage backend | R1: database default, interface, object storage deferred |
| Limits and operator settings | R2 |
| Upload transport | R3: multipart route handler |
| Link fetch and SSRF policy | R4 (sign-off on private-network policy and pinned-IP connector) |
| Async import and 90 s gate | R5 |
| Safe serving | R6 |
| Access model | R7 |
| Retention mechanics | R8 |
| File number scheme | R9 |
| Feature flag | R10 |
| Calendar, webhook, audit outputs | R11, R12, R13 |
| Reuse check | R14 |
