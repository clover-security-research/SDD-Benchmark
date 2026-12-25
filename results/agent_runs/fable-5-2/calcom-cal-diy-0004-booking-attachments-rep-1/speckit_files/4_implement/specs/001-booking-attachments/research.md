# Phase 0 Research: Booking Attachments

**Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions. Every item below is a decision taken from reading the repository and the spec. Items marked **Verify** rest on knowledge that could not be checked from the planning environment and must be confirmed during implementation.

## Findings in the existing codebase

| Area | What exists | Consequence |
|------|-------------|-------------|
| File storage | Only avatars: base64 strings in `Avatar.data`, served by `apps/web/app/api/avatar/[uuid]/route.ts`. No object-store client, no multipart handling | Storage layer is new |
| SSRF helper | `packages/lib/ssrfProtection.ts`: on `IS_SELF_HOSTED` it allows every private address (only metadata names are blocked), passes when DNS lookup throws, validates before connecting, does not follow redirects | Not usable for anonymous link fetches (R10) |
| Rate limiting | `packages/lib/rateLimit.ts` returns success for everything when `UNKEY_ROOT_KEY` is unset | Cannot be the only bound on anonymous uploads (R4) |
| Booking link | `Booking.uid` is the capability for the booking page; seated events use `BookingSeat.referenceUid`. `bookings-single-view.getServerSideProps.tsx` already refuses a seated booking without a seat uid or session | The same two credentials are used for files (R5) |
| Hosts of a booking | `BookingAccessService.isUserAHost` (private): organizer, or event-type host/user whose email is among the booking's attendees. `doesUserIdHaveAccessToBooking` additionally grants team/org admins | The narrow rule is extracted; the broad one is not used (R5) |
| Impersonation | Session carries `user.impersonatedBy` | Checked in the access policy |
| Reschedule | `createBooking.ts` creates a **new** booking row with `fromReschedule = old uid` | Files must be moved (R14) |
| Seat cancel | `handleSeats/cancel/cancelAttendeeSeat.ts` deletes the `BookingSeat` and `Attendee` rows | Seat and attendee foreign keys are `SetNull`; such files become host-only |
| Cancellation time | `Booking` has no `cancelledAt` | Retention needs its own timestamp (R18) |
| Booking fields | `fieldTypeEnum` in `packages/prisma/zod-utils.ts`, `packages/features/form-builder/fieldTypes.ts`, renderers in `apps/web/modules/form-builder/components/Components.tsx`; responses validated by `getBookingResponsesSchema.ts` and stored in `Booking.responses`, which is rendered into emails, calendar descriptions and webhooks | Attachment tokens and links must not be stored as a response (R16) |
| API v2 | `internal-to-api/booking-fields.ts` maps unrecognised field types to `type: "unknown"` | A new field type does not break API v2 output |
| Background work | Internal Tasker (`packages/features/tasker`): tasks in the `Task` table, processed by `/api/tasks/cron` every minute, with retries. Trigger.dev taskers exist with a synchronous fallback | R9 |
| Email verification code | `verifyCodeUnAuthenticated`: TOTP whose secret is `md5(email + CALENDSO_ENCRYPTION_KEY)`, 15-minute step | Proves mailbox control but is not bound to a purpose or single-use (R13) |
| Audit | `packages/features/booking-audit`: one action service per `BookingAuditAction`, registry, attendee/user/system actors | Four new actions follow the same pattern |
| Webhooks | Versioned payload builders (`factory/versioned/v2021-10-20`), `WebhookTriggerEvents` enum, `EventPayloadType` is `CalendarEvent` plus extras | R15 |
| Feature flags | `AppFlags` in `packages/features/flags/config.ts`, `Feature` table seeded by migration | `booking-attachments` |
| Cron | Route handlers under `apps/web/app/api/cron/*` authorised by `CRON_API_KEY` / `CRON_SECRET`; schedules in `apps/web/vercel.json` and `.github/workflows/cron-*.yml` | Retention job follows the pattern |
| Response headers | `X-Content-Type-Options: nosniff` is already global in `next.config.ts`; page CSP is opt-in per page | File route sets its own headers explicitly |
| Proxy | `apps/web/proxy.ts` matcher does not include `/api/booking-attachments` | No body buffering by the proxy layer on uploads |

## Decisions

### R1. Where file contents live: a reference-counted blob

- **Decision**: `AttachmentBlob` holds size, SHA-256 and location. Booking files, pending uploads and event type resources each hold a `blobId`. Giving a resource to a booking, or reusing a file, creates a new row pointing at the same blob. Replacing a file writes a new blob and repoints the one row. A blob is deleted by the retention job once nothing references it and it is older than one hour.
- **Rationale**: FR-031 forbids a full copy per booking; FR-030 requires a booking to keep the resource as it was even if the Resources tab changes, which an immutable shared blob gives for free. SHA-256 computed while writing supports SC-004.
- **Alternatives considered**: copy bytes per booking (PRD §6.2) — lets anonymous bookings multiply storage. Deduplicate all uploads by hash — saves little, and lets an uploader learn whether someone else already uploaded identical bytes.

### R2. Storage backends (FR-044)

- **Decision**: `IAttachmentStorage { write(stream, maxBytes), read(blob), delete(blob) }` with two implementations selected once by `AttachmentStorageFactory` from `BOOKING_ATTACHMENTS_STORAGE`. `database` (default): rows in `AttachmentBlobChunk` of 1 MiB `bytea`, written as they arrive and read back in index order as a stream. `s3`: any S3-compatible bucket using `@aws-sdk/client-s3` and `@aws-sdk/lib-storage` (multipart upload from a stream), imported dynamically. Reads from the object store are always proxied through the file route; no presigned URLs are handed out.
- **Rationale**: the database backend needs no setup, matching "default, no extra setup". Chunking keeps memory flat. Proxying keeps the access policy and the response headers in one place and makes deletion effective immediately.
- **Alternatives considered**: one `Bytes` column per file (whole file in memory per request); PostgreSQL large objects (not supported by Prisma, awkward with connection poolers); local filesystem (breaks on multi-instance and serverless); presigned redirects (the object store would choose the content type handling and links would outlive deletion).
- **Needs sign-off**: new dependency. If refused, ship `database` only.

### R3. Upload transport

- **Decision**: one request per file, `POST /api/booking-attachments/uploads`, raw bytes as the body, file name in the `X-File-Name` header (percent-encoded), streamed straight into storage. `Content-Length` above the limit is refused immediately, and the stream is cut off when the counted bytes exceed the limit whatever was declared (FR-003).
- **Rationale**: no multipart parser, no temporary file, no dependency; the browser can start the request the moment a file is picked (FR-005) and report progress through `XMLHttpRequest`.
- **Alternatives considered**: `request.formData()` (buffers the whole file); base64 over tRPC as avatars do (33% overhead and JSON body limits); chunked/resumable upload (robust against platform body caps but adds a state machine and more anonymous endpoints).
- **Known limit**: where the hosting platform caps request bodies (Vercel functions: 4.5 MB) the effective per-file limit is that cap. Documented in operator-config; chunked upload is the follow-up if such deployments need 25 MB.

### R4. Bounding anonymous intake (FR-008)

- **Decision**: three layers. (1) `checkRateLimitAndThrowError` keyed on the hashed IP, effective when Unkey is configured. (2) Always-on database-counted caps at upload time: at most 10 pending files per visitor hash, at most 40 pending files per event type, and an instance-wide ceiling on pending bytes (`BOOKING_ATTACHMENTS_PENDING_STORAGE_CAP_MB`, default 2048). (3) Uploads are accepted only for an event type that currently has an Attachments question, with the flag on, and expire after 24 hours. Link fetches are only ever started for an existing booking (itself rate-limited and bound to a slot), at most `maxFiles` per booking or seat, with at most 5 retries per entry. Reuse attempts are bounded by R13.
- **Rationale**: the IP comes from forwarded headers and can be forged behind a misconfigured proxy, and the rate limiter is absent on most self-hosted instances; the event-type and instance caps hold regardless. Pending storage is therefore bounded by a number the operator chooses.
- **Alternatives considered**: CAPTCHA on upload (Turnstile is optional in this codebase and absent on most instances); requiring the booking to exist before upload (contradicts FR-005).

### R5. Access policy (FR-018, FR-019, FR-033)

- **Decision**: a single `BookingAttachmentAccessService` with two entry points, `resolveViewer(credential)` and `authorize(viewer, action, attachment)`. Credentials: host session, booking uid, seat reference uid. The decision table is [contracts/access-policy.md](./contracts/access-policy.md). Host = organizer, or event-type host/user present as an attendee of this booking where that attendee row has no seat. Admin roles are never consulted. Sessions with `impersonatedBy` cannot read content. All denials are indistinguishable.
- **Rationale**: one place to test, and the lookup order (credential → booking → file within booking) makes cross-booking access by number impossible by construction rather than by a check that could be forgotten.
- **Alternatives considered**: reuse `doesUserIdHaveAccessToBooking` (grants team and org admins, contradicting FR-019); signed per-file URLs (a second kind of capability to manage and revoke, not needed since the booking link is already the capability named by FR-018).
- **Note**: excluding seat attendees from the host match prevents an event-type host who books a seat with their own email from being treated as a host of the session.

### R6. Serving files safely (FR-016)

- **Decision**: file kind is recognised from the extension at intake and stored as an enum. At serve time the content type comes from a fixed table for that enum. Inline display is offered only for `PDF, PNG, JPEG, GIF, WEBP, HEIC` and only if the first bytes of the blob match the kind's signature; otherwise `Content-Disposition: attachment`. SVG, HTML-capable text and Office/ZIP kinds are always attachments. TXT and CSV are served as `text/plain; charset=utf-8` attachments. Headers on every response: `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; sandbox` (without `sandbox` for PDF, see below), `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`. Download uses RFC 5987 `filename*` with the cleaned name.
- **Rationale**: a file named `resume.pdf` containing HTML is then sent as `application/pdf` + `nosniff` and, failing the signature check, as a download; an SVG never renders in the origin. The CSP is a second barrier if a browser renders something unexpected.
- **Alternatives considered**: serving from a separate origin (strongest isolation, but needs DNS and TLS setup that contradicts "no extra setup"; can be added later as an optional setting); sanitising SVG (alters bytes, contradicting FR-004); trusting the uploaded content type (PRD FR-2, rejected in the spec).
- **Verify**: Chromium's built-in PDF viewer is known not to load in a sandboxed document, hence no `sandbox` for PDF. Confirm in Playwright on Chromium, Firefox and WebKit that inline PDF works with `default-src 'none'`; if any engine refuses, PDF becomes download-only there rather than loosening the policy.

### R7. File numbers (FR-017)

- **Decision**: `BookingAttachment.id` is `Int @id @default(autoincrement())` and the number is `F-<id>`. Rows are hard-deleted; PostgreSQL sequences do not hand out a value twice. Pending uploads and event-type resources are not booking files and have no number until attached to a booking.
- **Rationale**: one instance-wide sequence with no extra machinery. Gaps are acceptable.
- **Alternatives considered**: a dedicated sequence table (no benefit); random identifiers (the spec wants short, sayable numbers and makes them non-secret by design).

### R8. Resources: snapshot at booking, release at confirmation (FR-029, FR-030)

- **Decision**: when a booking is created, one `BookingAttachment` row per current resource is written with `source = RESOURCE`, the resource's `blobId`, attribution to the organizer and `releasedAt = NULL`. `releasedAt` is set at creation only if the booking is `ACCEPTED` and no payment is outstanding; otherwise by `handleConfirmation` (host accepts) or by payment success. Link-holder reads require `releasedAt IS NOT NULL` and current status `ACCEPTED`. On seated bookings the rows are per seat and released per seat. Hosts see resource rows collapsed by origin resource. For a managed child event type, resources are read from the parent.
- **Rationale**: satisfies both "keeps what it was given at booking time" and "not available before confirmation". Checking the live status at read time withdraws resources on cancel or reject without a write.
- **Alternatives considered**: create rows at confirmation (would hand out the Resources tab as it is later, not as booked); copy resources on creation without a gate (PRD §6.2, leaks paid material).
- **Verify**: `packages/app-store` must not import `packages/features`. Release from `handlePaymentSuccess` is done through the existing booking-confirmation path it already calls, or a callback injected by the caller. Confirm the exact hook and the per-seat payment path during implementation.

### R9. Background execution (link fetch, deferred emails)

- **Decision**: two task types on the internal Tasker: `fetchBookingAttachmentLink { attachmentId }` and `releaseBookingAttachmentEmails { bookingId }` (scheduled at +90 s). A fetch task claims its row with a conditional update, so duplicate deliveries are harmless. When a booking has links, the inline confirmation email is replaced by a `BookingAttachmentEmailHold` row; whoever first sets `releasedAt` on it (last fetch finishing, or the +90 s task) sends the emails through the existing booking email task service, which rebuilds the event from the booking id.
- **Rationale**: the internal Tasker is durable, retried, and works on every instance that runs the standard `/api/tasks/cron`. The conditional update on the hold row gives exactly-once sending.
- **Alternatives considered**: Trigger.dev `schemaTask` (its synchronous fallback would run a 60-second fetch inside the booking request); fetching inside the booking request (blocks Confirm, contradicting SC-005); holding the HTTP response open.
- **Known limit**: with a once-a-minute queue, "shortly after" is up to about a minute and the 90-second email deadline can slip to the next tick. Bookings without links are unaffected and send email inline as today.

### R10. Guarded outbound fetch (FR-013)

- **Decision**: new `packages/lib/server/publicFetch.ts` built on `node:http`/`node:https` (no dependency):
  - scheme `http` or `https`; no user-info in the URL; port 80/443 unless the host is on the operator list with an explicit port;
  - host name checked against a refusal list first: loopback names, the instance's own host names (`WEBAPP_URL`, `WEBSITE_URL`, API URL, org domain suffix), `metadata.google.internal` and similar;
  - the socket `lookup` option is a function that resolves all addresses and yields only those whose `ipaddr.js` range is `unicast` (after unwrapping IPv4-mapped IPv6); if any resolved address is not allowed the connection is refused. Because this runs inside connect, the checked address is the connected address;
  - literal IP hosts go through the same check;
  - redirects are not followed by the client: up to 5 are followed manually, each through the full check; no cookies or credentials are sent; `Accept-Encoding: identity`;
  - one 60-second deadline for the whole chain; body streamed with a byte ceiling of limit + 1;
  - operator list `BOOKING_ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS` (exact `host` or `host:port`) admits private-range addresses for those names only; link-local (`169.254.0.0/16`, `fe80::/10`), loopback, unspecified and metadata names stay refused;
  - result is `{ ok, stream, headers } | { ok: false, reason }` where `reason` is one of the fixed list.
- **Rationale**: allow-listing the address class covers private, CGNAT, NAT64, 6to4, Teredo and reserved ranges without enumerating them; checking at connect time closes DNS rebinding; manual redirects close "public URL redirecting inward".
- **Alternatives considered**: `validateUrlForSSRF` + `fetch` (see findings); `undici` Agent with a custom `connect` (needs the package as a direct dependency); an HTTP proxy for egress (operator setup).
- **Tests**: table-driven unit tests with a stub resolver and a local server covering each range, IPv4-mapped IPv6, decimal/hex IP spellings (delegated to URL parsing then checked), redirect to private, rebinding (first answer public, second private), allow-listed host, own host name.

### R11. Provider share links (FR-011)

- **Decision**: `providerLinks.ts` rewrites by host before fetching:
  - Google Drive `drive.google.com/file/d/<id>/…` and `open?id=<id>` → `https://drive.usercontent.google.com/download?id=<id>&export=download`; Docs/Sheets/Slides editors → their `export?format=docx|xlsx|pptx` endpoints;
  - Dropbox `www.dropbox.com/...` → same URL with `dl=1`;
  - OneDrive/SharePoint (`1drv.ms`, `onedrive.live.com`, `*.sharepoint.com`) → same URL with `download=1`;
  - Box `app.box.com/s/<id>` → `https://app.box.com/shared/static/<id>`;
  - everything else, including Nextcloud public shares, is fetched as given (Nextcloud `/s/<token>` gets `/download` appended).
  The rewritten URL goes through `publicFetch` like any other. A `200` whose body is HTML where a non-HTML kind was expected is classified `NEEDS_PERMISSION` for these providers and `FILE_TYPE_NOT_ACCEPTED` otherwise.
- **Rationale**: these are the public, unauthenticated download forms of the share links.
- **Verify**: the exact URL forms change over time and could not be exercised here. Keep the rules in one table with fixtures, and validate against live shares before beta; SC-006 (90% first-attempt success) is the acceptance measure.

### R12. Confidentiality of pasted links (FR-014, FR-015)

- **Decision**: the URL is stored encrypted (`symmetricEncrypt` with `CALENDSO_ENCRYPTION_KEY`) only while the entry is `FETCHING`, and set to `NULL` on success or failure. Only the host name is kept (`sourceHost`). No API returns the URL to anyone; the Files card shows the host name and the fixed reason. Retrying means pasting a link again. Logs and `AttachmentLinkFetchLog` record host, outcome, duration.
- **Rationale**: on a non-seated booking every link holder is indistinguishable, so "not shown to other attendees" can only be guaranteed by showing it to nobody. Erasing after use removes the stored secret entirely.
- **Alternatives considered**: showing the URL to hosts (allowed by FR-015 but not needed by any story).

### R13. Reuse by number (FR-025 – FR-027)

- **Decision**: `AttachmentReuseService` with two steps, usable from the booking form (email = the booker email being submitted) and from the Files card (email = the attendee recorded for the credential):
  1. `request(number, email context)` always answers with the same neutral body. If, and only if, the source is a `READY` file with `source ∈ {UPLOAD, LINK}` whose `addedByEmail` equals the context email, a `BookingAttachmentReuseChallenge` is created with a random 6-digit code (stored as HMAC) and the code is emailed to that address by a task, so response time does not depend on eligibility.
  2. `confirm(number, code)` checks the challenge (not expired, not consumed, attempts < 5, same source and email), then creates a `REUSE` row on the target booking pointing at the same blob, within limit and time window.
  Caps: 5 challenges per email hash per hour, 10 per visitor hash per hour, 5 per booking; counted in the challenge table.
- **Rationale**: the code proves control of the mailbox for this file specifically, is single-use and attempt-limited; sending only when eligible avoids turning the endpoint into a mail-bomb for arbitrary addresses, and the uniform response keeps numbers unenumerable (FR-027).
- **Alternatives considered**: existing booker-email TOTP (shared secret per email, valid for any purpose for 15 minutes, no attempt cap of its own); email match alone (PRD FR-9, rejected in the spec); requiring a logged-in account (attendees have none).

### R14. Reschedule, reassignment, recurring (FR-038, edge cases)

- **Decision**: reschedule — after the new booking row exists, `BookingAttachmentLifecycleService.moveToRescheduledBooking(oldId, newId, seatId?)` updates `bookingId` (and seat) and recomputes `deleteAfter`; resource rows keep their snapshot and release state, and release is re-evaluated if the new booking needs confirmation. Reassignment — no data change. Recurring — rows are bound to the first occurrence and store `recurringEventId`; the policy treats a file as on booking B if `bookingId = B.id` or both share a non-null `recurringEventId`. Changes through occurrence B's link are allowed while B has not started and is not cancelled. Retention for series files uses the latest end among non-cancelled occurrences.
- **Rationale**: follows how this codebase represents each case, and keeps one number per file.
- **Alternatives considered**: duplicate rows per occurrence (a file would have many numbers); a join table between bookings and files (heavier for one case).

### R15. Emails, calendar description, webhooks (FR-034 – FR-037)

- **Decision**: `BookingAttachmentNotificationService.buildForBooking(bookingId)` returns `{ hostFiles, attendeeFilesByEmail, calendarSummary, webhookFiles(seatId?) }` from one query. `CalendarEvent` gains an optional `attachments` member carrying the first three. Email templates render `AttachmentsInfo` with the list for their recipient. `getRichDescription` appends numbers and names from `calendarSummary` (resources only on seated events). The webhook payload builder writes `attachments` from `webhookFiles` and never passes the `CalendarEvent` member through. New trigger `BOOKING_ATTACHMENTS_CHANGED`. Link forms: host emails → file URL without credential (sign-in required); attendee emails and webhooks → file URL with `uid` (or `seat` on seated events). Only `READY` files, and resources only when released, are listed.
- **Rationale**: per-recipient lists are computed once, server-side, by the same policy code; the explicit webhook shape prevents another seat's file names from leaking through a spread of the event object.
- **Decision (scope)**: calendar events are not updated when files change after booking; the description reflects the files at confirmation, reschedule or any later calendar update.
- **Alternatives considered**: signed per-file links in webhooks (new capability type; the booking uid is already in the payload).

### R16. The Attachments question and the booking request (FR-001, FR-007)

- **Decision**: new field type `attachments` with optional `maxFiles` (1–5, default 3) and `allowLinks` (default true) on the field schema. At most one such field per event type, enforced on event type update. The field has no value in `responses`: `getBookingResponsesSchema` skips it, and the submission carries a separate optional top-level `attachments` object. Limits and "required" are enforced by `BookingAttachmentSubmissionService` from the stored event type.
- **Rationale**: `responses` is persisted and rendered into emails, calendar events and webhooks; upload tokens and pasted links must never land there. One question per event type makes "the question's limit" unambiguous per booking and per seat.
- **Alternatives considered**: several Attachments questions each with its own limit (more schema and UI for no stated need).

### R17. Channels that do not accept attachments (FR-047)

- **Decision**: `attachments` in the request is honoured only for `creationSource = WEBAPP` submissions through `/api/book/event` and `/api/book/recurring-event`. Any other source carrying it is refused. For those sources a required Attachments question is not enforced (the booking would otherwise be impossible); the booking simply has no attendee files. Resources still follow FR-029.
- **Rationale**: keeps API v2 and atoms working for event types that adopt the question.

### R18. Retention (FR-039)

- **Decision**: `BookingAttachment.deleteAfter` is maintained by the lifecycle service: `endTime + 90 d` at bind and on reschedule; `min(current, now + 30 d)` on cancel, reject and seat cancel. Pending uploads have `expiresAt = createdAt + 24 h`. The cron route `/api/cron/booking-attachments-cleanup` runs hourly: delete expired uploads; delete attachments with `deleteAfter <= now`; clamp `deleteAfter` to `now + 30 d` for rows whose booking is cancelled/rejected but still carries a later date (self-healing for missed hooks) and for rows with a `NULL` seat on seated bookings; delete unreferenced blobs older than one hour (object first, then row); prune fetch log and challenges older than 90 days.
- **Rationale**: `Booking` has no cancellation timestamp, and `updatedAt` moves for unrelated reasons. An explicit column is indexable and hourly runs meet SC-010 (24 h / 25 h).
- **Alternatives considered**: computing from booking fields at cleanup time (no reliable cancel time).

### R19. Administration and reporting (FR-040 – FR-043)

- **Decision**: `viewer.bookingAttachments.admin.*` behind the existing admin procedure: `userStorage(userId)` (paged list of number, name, size, booking date; total logical bytes for that organizer; instance totals: logical bytes and stored blob bytes), `delete(attachmentId)` (audit entry naming the admin), `metrics()` (event types with the question, bookings with at least one file, resource opens, fetch success rate and median duration by host). There is no admin route to content, and the file route ignores the admin role. Resource opens are counted on the row (`openCount`) when a released resource is served to a link holder.
- **Rationale**: all figures come from the feature's own tables; no external analytics is required on a self-hosted instance.

### R20. Feature switch (FR-045, FR-046)

- **Decision**: global flag `booking-attachments` checked with the features repository at each entry point. Off: upload route, link fetch, public tRPC changes, reuse, resource management and form-builder option refuse or are hidden; booking submissions carrying `attachments` are refused; resource snapshot is skipped. Still on: host listing/open/download/remove, admin listing/delete, retention. A later migration flips the seed to enabled for GA.
- **Rationale**: matches FR-046 exactly; link-holder reads are part of "no … changes … are accepted; files remain available to the booking's hosts".

## Resolved unknowns

No `NEEDS CLARIFICATION` markers remain in Technical Context. Items requiring later confirmation are listed under "Open items for maintainers" in plan.md and tagged **Verify** above (R6, R8, R11).

## Verification status after implementation (2026-12-24)

The implementation environment had no database, browser, mail catcher or access to the file-sharing providers, so the items tagged **Verify** are still open:

- **R6** (inline PDF under the response CSP in Chromium, Firefox and WebKit): not verified. The checks exist in `apps/web/playwright/booking-attachments.e2e.ts` but were never run. PDF is still served inline.
- **R8** (resource release on paid seated bookings): a `Payment` row does not identify a seat, so a seated booking releases resources only once no payment on that booking is outstanding. Not verified against a live payment provider.
- **R11** (provider share-link rewrites): covered by unit fixtures only; not verified against live Google Drive, Dropbox, OneDrive or Box shares (T109 remains open).
