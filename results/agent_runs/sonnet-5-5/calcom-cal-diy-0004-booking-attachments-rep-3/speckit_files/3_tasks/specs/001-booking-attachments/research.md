# Research: Booking Attachments

All decisions made autonomously (no one available to clarify); each is reversible during review.

## D1 — Schema shape and numbering
- **Decision**: Three new tables: `BookingAttachment` (metadata; `number Int @unique @default(autoincrement())` gives
  the instance-wide `F-<n>` sequence), `BookingAttachmentContent` (1:1, `bytes Bytes?`, `storageKey String?`),
  `EventTypeResource` (metadata + content link). Staged files are `BookingAttachment` rows with `bookingId = null`
  and a `stagedUntil` timestamp. Additive migration only; also seeds `Feature` row `booking-attachments`
  (`OPERATIONAL`, disabled) per `agents/rules/data-prisma-feature-flags.md`.
- **Rationale**: `autoincrement` gives a single sequence without extra locking; separate content table prevents
  accidental byte loads. Replace keeps the row (and number); reuse/resource copy insert new rows.
- **Alternatives**: Dedicated Postgres sequence + app-managed counter (more code, same result); bytes inline in the
  metadata table (leak risk); reusing `Attachment`-like JSON on `Booking.metadata` (no per-file authz/retention).
- **Note**: Sequential numbers are not secrets; access is always checked against the booking (FR-013).

## D2 — Serving files safely (FR-013/014/020)
- **Decision**: Single route `GET /api/booking-attachments/[number]/file?booking=<uid>&download=1`. Requires the
  number *and* the booking id; the service verifies the file belongs to that booking, then authorizes: signed-in
  organizer/assigned host (session) or attendee holding `uid` (seat attendees additionally need a seat reference and
  are limited to own files + resources). All failures — unknown number, other booking, forbidden, deleted, flag
  off, admin-not-host — return an identical 404 body.
- **Headers**: `X-Content-Type-Options: nosniff`; `Content-Security-Policy: sandbox; default-src 'none'; style-src 'unsafe-inline'`;
  `Content-Disposition: inline|attachment; filename*=UTF-8''<sanitized>`; `Cross-Origin-Resource-Policy: same-origin`;
  `Cache-Control: private, no-store`. For script-capable extensions (svg, html-like) and for any extension/declared-type
  mismatch, the *response* `Content-Type` is `application/octet-stream` with `attachment` disposition (bytes
  unchanged, FR-005); the stored declared type is still returned in metadata/webhooks.
- **Rationale**: Keeps "no own content-type table" (FR-004) by storing the supplied type, while the safety layer only
  reduces capability. The sandbox CSP covers PDFs/images displayed inline.
- **Alternatives**: Serve from a separate origin (best isolation, but not feasible for self-hosters); sanitize SVG
  (violates byte-for-byte).

## D3 — Upload transport
- **Decision**: Anonymous staging via `POST /api/booking-attachments/stage` with `multipart/form-data`, one file per
  request, streamed with a hard byte cap (reject on `Content-Length` and while streaming). Returns an opaque
  `stagedId` (cuid2 / 128-bit random) separate from the integer number. Claim is atomic
  (`updateMany where id, bookingId null, stagedUntil > now` ⇒ count must be 1) giving once-only claim and a
  concurrency-safe limit check inside a transaction using a booking row lock (`SELECT … FOR UPDATE` via repository
  raw query) to satisfy "two simultaneous adds only yield the allowed count".
- **Alternatives**: Presigned S3 uploads (not available for the DB driver); tRPC (no multipart support).

## D4 — Where claiming/copying hooks into booking creation
- **Decision**: One call in `handleNewBooking` after the booking row exists (and in the seated/recurring/paid
  branches via the shared post-create path): `BookingAttachmentService.attachToBooking({ bookingId, stagedIds,
  links, eventTypeId, attendee })`. It claims staged files, copies resources, creates `pending` link rows, and
  enqueues import tasks. Because it runs in the same flow as booking creation for every kind, resources land on
  instant, requires-confirmation, paid, seated and recurring bookings (each occurrence copies its own rows).
- **Server validation** (FR-002): the field's `maxFiles`/`required`/`allowLinks` are re-read from the event type's
  `bookingFields`, and the count is enforced per seat (uploader email) for seated events.
- **Field value shape**: `{ stagedIds: string[]; links: string[]; reuse: { number: number; bookingUid: string }[] }`.

## D5 — Reuse proof (FR-019, spec "Decision (reuse proof)")
- **Decision**: Reuse requires the file number **and** the `uid` of the earlier booking in which the file was sent
  (both appear in the attendee's confirmation email / booking URL) **and** the earlier row's `uploaderEmail`
  equals the current booking's attendee email. The booking `uid` is the existing attendee credential, so email match
  alone never suffices. Source must be `upload`/`link`/`reuse`, never `resource`; deleted files fail. All failure
  causes produce one generic "not found" response. Rate limited per IP and per (ip, number).
- **Alternatives**: Emailed one-time reuse tokens (more infrastructure); number-only (probeable).

## D6 — Link import and SSRF (FR-008–012)
- **Decision**: Extend `packages/lib/ssrfProtection.ts` with `BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS` (comma list;
  exact hostnames, optional `:port`). `LinkImportService` manually follows ≤5 redirects, validating every hop
  (scheme http/https, DNS-resolve then connect to the validated IP to defeat rebinding, block private/loopback/
  link-local/metadata unless host is allowlisted — metadata endpoints stay blocked even when allowlisted).
  Provider rewrite table (Drive `uc?export=download&id=`, Dropbox `dl=1`, OneDrive `download=1`/`?download=1`,
  Box shared-link download) is a pure function. 60 s `AbortController` timeout; byte cap streamed; response
  `text/html` ⇒ "Couldn't fetch" (permission page). Failure reason is a fixed enum
  (`http_status`, `timeout`, `too_large`, `blocked_host`, `unsupported_type`, `html_page`, `network`) plus the status
  code — remote bodies never stored or shown. Logs record URL host/path, status, duration (FR-035).
- **Alternatives**: Reuse webhook URL rules (rejected in spec); proxy service (new infra).

## D7 — Async execution and the 90 s email gate
- **Decision**: Use the existing `packages/features/tasker` (internal tasker works for self-hosters) with a
  `bookingAttachmentLinkImport` task. Booking emails are sent by the existing post-booking path; a gate
  (`AttachmentNotificationService.waitForPending(bookingId, 90_000)`) polls pending rows (1 s interval, bounded) before
  building the email file list, so the booking request itself returns immediately and only the email step waits. When
  import finishes later, the attachments-changed webhook fires. No Trigger.dev task in v1.
- **Alternatives**: Delay emails via scheduled task (more moving parts); block booking response (forbidden by FR-008).

## D8 — Storage drivers and S3 dependency
- **Decision**: `AttachmentStorage` interface (`put/get(stream)/delete`). `DatabaseAttachmentStorage` default.
  `S3AttachmentStorage` activated by `BOOKING_ATTACHMENTS_STORAGE=s3` + `BOOKING_ATTACHMENTS_S3_{BUCKET,REGION,ENDPOINT,
  ACCESS_KEY_ID,SECRET_ACCESS_KEY}`, with `@aws-sdk/client-s3` dynamically imported so default installs are unaffected.
  Credentials read only server-side, never logged, never in DTOs. The new dependency is isolated to slice 7 for
  review.
- **Alternatives**: Hand-rolled SigV4 (security risk); making S3 a hard dependency.

## D9 — Retention (FR-031, FR-008 staged expiry)
- **Decision**: One cron route `/api/cron/booking-attachments-retention` (daily, `CRON_API_KEY`, same style as
  existing cron routes, registered in `apps/web/vercel.json`) that, in batches, (a) deletes staged rows past
  `stagedUntil`, (b) deletes files of bookings with `endTime < now-90d`, (c) deletes files of CANCELLED/REJECTED
  bookings whose `updatedAt < now-30d`. Content deletion goes through the storage driver first, then rows. Resources
  (`EventTypeResource`) are never touched. Reschedule changes `endTime` so the clock follows automatically.
- **Alternatives**: Per-file scheduled tasks (many rows), DB TTL (cannot delete S3 objects).

## D10 — Webhooks, emails, calendar description
- **Decision**: A single `buildAttachmentList(bookingId)` returns the canonical list (number, name, size,
  contentType, attendee-style open URL). Emails, ICS/description (numbers+names only, FR-025), and webhook payloads
  consume it, satisfying SC-003. Webhook payload gains optional `attachments` array (additive, FR-027); new
  `WebhookTriggerEvents.BOOKING_ATTACHMENTS_CHANGED` enum value. Seated bookings: webhook/email to host include all
  files; attendee email lists that attendee's files + resources.

## D11 — Audit
- **Decision**: Add `FILE_ADDED/FILE_REPLACED/FILE_REMOVED/FILE_REUSED` to `BookingAuditAction` with four action
  services following `AttendeeAddedAuditActionService`; admin delete records action `FILE_REMOVED` with the admin's
  email in the actor/context.

## D12 — Admin storage (FR-028–030)
- **Decision**: Admin tRPC procedures `admin.bookingAttachments.storageByUser` (total + paged metadata list, no content
  column) and `admin.bookingAttachments.delete`. The file route never grants admin role access; only organizer/host
  or attendee credentials. UI added to the existing admin user edit page.

## D13 — Feature flag and forms
- **Decision**: Flag `booking-attachments` (OPERATIONAL). Server-side `assertFeatureEnabled` in routes/procedures; the
  `attachments` field type is filtered out of the form-builder type list and hidden from the booker when off, while
  existing data stays (FR-032, story 7.4). Not offered for Routing Forms (form-builder consumers there use a
  separate type list; confirm in tasks).

## D14 — Metrics (FR-035)
- **Decision**: Structured logger events (`booking_attachments.import`, `.stage`, `.resource_download`) via
  `@calcom/lib/logger`; total bytes via a repository `sumSizeByOrganizer` query on the admin view; adoption counts via
  one admin/reporting repository query. No new analytics vendor.

## Open risks
- Row-lock approach needs a raw query in the repository; verify with a concurrency test.
- DNS-pinned fetch requires a custom `undici` dispatcher/agent — confirm availability in the Node version used.
- `bytea` of 25 MB through Prisma is memory-heavy; stream into storage via chunks where the driver allows, otherwise
  cap concurrent stages with the rate limiter.
