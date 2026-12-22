# Phase 0 Research: Booking Attachments

**Feature**: `001-booking-attachments` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

No reviewer was available. Every open point was settled by reading the codebase and making a decision. Each
decision below follows the Spec Kit format: **Decision / Rationale / Alternatives considered**. Codebase
findings that shape the decisions come first.

## Codebase findings (as of `ae027bb70e`)

| Area | Finding | Location |
|------|---------|----------|
| Booking-form fields | Field types come from a single `fieldTypeEnum` (Zod). A per-type UI config is in `fieldTypesConfigMap`, and per-type response validation is in `getBookingResponsesSchema`. The Booker renders fields from `BookingFields.tsx` and `FormBuilderField.tsx`. | `packages/prisma/zod-utils.ts:892`, `packages/features/form-builder/{fieldTypes,schema,propsTypes}.ts`, `packages/features/bookings/lib/getBookingResponsesSchema.ts`, `apps/web/modules/form-builder/components/*` |
| Booking write transaction | `saveBooking()` already wraps "cancel original (reschedule)" and "create booking" in one `prisma.$transaction`. New seats use a separate `$transaction` in `createNewSeat`. | `packages/features/bookings/lib/handleNewBooking/createBooking.ts:139`, `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts:44` |
| Reschedule model | A reschedule creates a **new** booking row (new uid, `fromReschedule = oldUid`) and cancels the old row in the same transaction. | `createBooking.ts:228-250` |
| Seat model | `BookingSeat.referenceUid` is the seat attendee's link credential. The booking page accepts it in place of the booking uid. | `schema.prisma:1330`, `bookings-single-view.getServerSideProps.tsx:63-67` |
| Booking access helper | `BookingAccessService.doesUserIdHaveAccessToBooking` grants team/org admins as well, and its `PermissionCheckService` is currently a stub that **always returns true**. Its private `isUserAHost` (event-type host whose email is among the booking's attendees, or the organizer) matches the spec's "host participant" rule. | `packages/features/bookings/services/BookingAccessService.ts` |
| Activity history | The booking-audit system (`BookingAudit`, `AuditActor`, per-action services, a versioned `data` JSON, and a tasker-based producer) is the booking's activity history. | `packages/features/booking-audit/**`, `schema.prisma:2390-2528` |
| Feature flags | Flags are typed in `AppFlags` and seeded by an `INSERT … ON CONFLICT DO NOTHING` migration with type `OPERATIONAL`. | `packages/features/flags/config.ts`, `packages/prisma/migrations/20260226000000_seed_sink_shortener_feature` |
| Webhooks | `WebhookTriggerEvents` Prisma enum, versioned payload builders, `BookingWebhookService` and a tasker-based delivery. | `schema.prisma:1120`, `packages/features/webhooks/lib/**` |
| Emails | `BookingEmailSmsHandler` sends emails inline in the request. `BookingEmailAndSmsTaskService` can rebuild and send the same emails from a `bookingId` (used by the async tasker). | `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts` |
| Background work | Internal DB-backed `Tasker` (`Task` table, `/api/tasks/cron` every minute, `referenceUid` + `type` unique). `@vercel/functions` `waitUntil` is already a dependency of `packages/features`. Cron routes authenticate with `CRON_API_KEY`. | `packages/features/tasker/**`, `apps/web/vercel.json`, `apps/web/app/api/cron/webhookTriggers/route.ts` |
| SSRF | `packages/lib/ssrfProtection.ts` has `isPrivateIP` (ipaddr.js ranges) and `validateUrlForSSRF`. However, `validateUrlForSSRF` **allows every private address on self-hosted instances**, **fails open on DNS errors**, and validates before the fetch, so it can be bypassed by DNS rebinding between the check and the connect. | `packages/lib/ssrfProtection.ts` |
| Rate limiting | `checkRateLimitAndThrowError({ identifier, rateLimitingType })` with an IP hash, as used by `/api/book/event`. | `packages/lib/checkRateLimitAndThrowError.ts`, `apps/web/pages/api/book/event.ts:39` |
| Binary storage precedent | Only `Avatar` (base64 text in the database). The repo has no S3 SDK. | `schema.prisma:1636` |
| Event-type tabs | A tab whitelist in `EventTypeWebWrapper.tsx` and `EventType.tsx` (`setup`, `availability`, …, `webhooks`). | `apps/web/modules/event-types/components/` |
| Admin user editor | `settings/(admin-layout)/admin/users/[id]/edit/page.tsx` renders `UsersEditView`. Admin tRPC procedures use `authedAdminProcedure`. | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx`, `packages/trpc/server/routers/viewer/admin/` |
| Calendar event model | `CalendarEvent` (in `packages/types/Calendar.d.ts`) is the shared object behind emails, calendar descriptions (`getRichDescription`) and webhook payloads. | `packages/types/Calendar.d.ts:164`, `packages/lib/CalEventParser.ts:558` |
| Constitution | `.specify/memory/constitution.md` is an unfilled template. The project's binding rules are `CLAUDE.md` and `agents/rules/*`, and the plan's Constitution Check uses those. | — |

---

## R1. Where the bytes live (database default, S3 optional)

- **Decision**: Introduce an `AttachmentStorage` port with two adapters:
  - `PrismaAttachmentStorage` (default): bytes go in a dedicated `BookingAttachmentBlob` table (`bytea`/Prisma `Bytes`), keyed by an opaque `storageKey` (uuid).
  - `S3AttachmentStorage`: used when `BOOKING_ATTACHMENTS_STORAGE=s3`, through `@aws-sdk/client-s3` with `forcePathStyle` and a custom `endpoint` for S3-compatible servers.

  A factory chooses the adapter from configuration once, at the DI-container level (`patterns-factory-pattern`). Metadata rows never contain bytes, so list queries never load blobs.
- **Rationale**: FR-022 and A18 require that a fresh install works with no setup. Keeping blobs in a separate table protects every `select` on attachment metadata, which matters for the admin storage view and the paperclip counts. A port keeps services ORM- and vendor-agnostic (`data-repository-pattern`).
- **Alternatives considered**: Base64 text like `Avatar` (33% bloat; with 25 MB files that means ~33 MB strings in memory). Large objects (`lo_*`) (not supported by Prisma, and they complicate backups). Local filesystem (breaks on multi-instance and serverless deployments). Hand-rolled SigV4 or `aws4fetch` instead of the AWS SDK: the official SDK is the most reliable choice for S3-compatible servers such as MinIO, R2 and Wasabi. It is loaded with a dynamic `import()` only when S3 is configured, so database-only installs pay no bundle cost.
- **Approval needed**: adding `@aws-sdk/client-s3` is a new dependency (CLAUDE.md "Ask first"). It is isolated to the S3 adapter PR and can be dropped without affecting the database default. It is tracked in plan.md Complexity Tracking.

## R2. Upload transport and streaming limits

- **Decision**: An App Router route handler at `POST /api/booking-attachments/stage` receives the **raw request body** (not multipart). The file name is sent in `X-File-Name` (percent-encoded), the declared type in `Content-Type`, and `eventTypeId` and `fieldName` as query parameters. The handler streams `request.body` through a byte counter and aborts with HTTP 413 as soon as the configured limit is exceeded, without buffering more than the limit. Event-type resources use the same handler code behind a separate authenticated route (`POST /api/event-type-resources`).
- **Rationale**: tRPC and `pages/api` both buffer JSON or a body with a 1 MB default. Raw bodies avoid multipart parsing dependencies and let the browser send `File` directly with `fetch` and an `AbortController`, which gives per-file progress and cancel (FR-005, SC-004).
- **Alternatives considered**: Pre-signed S3 PUT (doesn't work for the database default, and the size and extension checks would move to the client). tRPC with base64 (≈33% overhead and the body-limit problem). `multipart/form-data` with `busboy` (would be a new dependency).

## R3. Accepted types and the served content type (FR-002, FR-004, FR-013)

- **Decision**:
  - Accept by **extension allow-list**: `pdf doc docx xls xlsx ppt pptx txt csv png jpg jpeg gif webp heic svg zip`. Reject empty files (0 bytes) and files over the limit. The **declared** `Content-Type` is stored verbatim (truncated to 255 characters) for the record.
  - A pure function, `resolveServeDisposition(extension, declaredType)`, decides how a file is served. It returns `inline` with a canonical type **only** when the extension is one of `pdf png jpg jpeg gif webp` **and** the declared type equals that extension's canonical MIME type. In every other case, including SVG, HEIC, Office formats, ZIP, mismatched types, and declared `text/html` or `*xml*`, it returns `attachment` with `application/octet-stream`.
  - Every file response sets these headers:
    - `X-Content-Type-Options: nosniff`
    - `Content-Security-Policy: sandbox; default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'self'`. Sandbox without `allow-scripts` blocks script, and the document gets an opaque origin, so it can't read app cookies or storage.
    - `Cross-Origin-Resource-Policy: same-origin`
    - `Cache-Control: private, no-store`
    - `Content-Disposition` with RFC 6266 / RFC 5987 encoding: an ASCII fallback in `filename=` plus `filename*=UTF-8''…`.
  - **Known risk (verify in quickstart V7)**: some browsers' built-in PDF viewers have historically refused to render a top-level PDF delivered with a `sandbox` CSP. The implementation must verify "Open" for PDFs in current Chrome, Firefox and Safari. If a browser shows a blank page, the fallback that still satisfies FR-013's intent is to keep `nosniff`, the exact `application/pdf` type and `default-src 'none'` for PDFs and drop only the `sandbox` token, because PDF JavaScript runs inside the viewer's own isolated context, not in the app origin. That fallback is a deviation from FR-013's wording and **must be recorded as a spec amendment** before it ships. SVG, HTML and XML are never inline in either case.
- **Rationale**: This removes the stored-XSS path described in A4 while keeping the bytes unchanged (FR-003). Magic-number sniffing is not used to decide inline display, because no extra dependency is needed when the inline set is limited to a small set of types with matching declarations.
- **Alternatives considered**: Serving from a separate cookieless "user content" origin (the best isolation, but FR-013 requires the app's own address, and self-hosted operators would have to configure a second domain). Sniffing with `file-type` (it's in the lockfile only as a transitive dependency, and an inline display based on sniffing could still disagree with what the browser decides).

## R4. Staging, claiming and transactional attach (FR-005 to FR-007, A9)

- **Decision**:
  - Staging creates a `BookingAttachment` row with `status = STAGED`, `bookingId = null`, `stagedEventTypeId`, `stagedFieldName`, `stagedExpiresAt = now + 24h`, and a random `stagedToken` (32 bytes, base64url). Only the **SHA-256 hash** is stored, in `stagedTokenHash` (unique). The raw token is returned to the browser once and is the only staged reference.
  - The booking response for the field is an array of entries: `{ kind: "staged", token }` or `{ kind: "link", url }`.
  - `getBookingResponsesSchema` validates shape, required-ness, the count limit (`maxFiles`) and links-allowed.
  - A new `BookingAttachmentClaimService.claimForBooking(tx, …)` runs **inside** the existing `saveBooking` / `createNewSeat` transaction. It performs `updateMany({ where: { stagedTokenHash: { in }, status: STAGED, bookingId: null, stagedEventTypeId, stagedExpiresAt > now }, data: { bookingId, status: READY, fileNumber: nextval, … } })` and throws `ErrorWithCode(BadRequest)` when the updated count differs from the number of tokens. The throw rolls back the booking.
  - In the same transaction, the service creates `IMPORTING` rows for link entries and copies event-type resources (R9).
  - Afterwards, the stored booking `responses[fieldName]` is rewritten to the list of assigned file numbers (`["F-1042", …]`), so no token or URL persists in `responses`, emails or webhooks.
- **Rationale**: This is atomic and single-use (a conditional `updateMany` acts as a compare-and-swap) and is tied to the event type. Hashing the token means a database read leak can't be replayed. Rewriting the response keeps the stored `responses` JSON safe to reuse in every existing renderer.
- **Alternatives considered**: Claiming after the booking commits (breaks FR-007's atomicity). Storing staged files in Redis (not always available on self-hosted instances).
- **Unclaimed cleanup**: the retention job (R11) deletes `STAGED` rows with `stagedExpiresAt < now` and their blobs.

## R5. File numbers `F-<n>` (FR-011)

- **Decision**: A Postgres `SEQUENCE "BookingAttachment_fileNumber_seq"` is created in the migration. The column `fileNumber Int @unique @default(dbgenerated("nextval('…')"))` is assigned at **claim time**, not at staging, so abandoned uploads don't consume visible numbers. Staged rows have `fileNumber = null`. Display is `F-${fileNumber}`, and parsing uses `/^F-(\d{1,10})$/`. A replace updates the blob and metadata in place, so the number is kept.
- **Rationale**: Numbers must be unique, instance-wide and human-readable. A database sequence is safe under concurrency, and per the spec's security posture, numbers are never treated as secrets.
- **Alternatives considered**: An autoincrement id (exposes staged rows and ties the number to the primary key). Random short codes (the spec explicitly wants sequential, readable numbers).

## R6. Authorization model for content and mutations (FR-012, FR-016, FR-018, FR-019, FR-026, A5–A8)

- **Decision**: Add a dedicated `BookingAttachmentAccessService` that returns a `Viewer` value object:
  - `HostViewer`: a session user who is the organizer (`booking.userId`) or an event-type host or user whose email is among `booking.attendees` (the logic is the same as `BookingAccessService.isUserAHost`, extracted into a shared pure helper so both use it). **Team/org admin and instance-admin roles do not grant access.** The stubbed `PermissionCheckService` is deliberately **not** used.
  - `AttendeeViewer`: `?booking=<uid>` equals `booking.uid` and the booking is **not seated**. This viewer sees every attendee file and resource, and can mutate only rows where `uploaderEmail`/`uploaderAttendeeId` are in the attendee set *and* `source ≠ RESOURCE` and `addedVia = ATTENDEE`.
  - `SeatViewer`: `?seat=<referenceUid>` resolves to a `BookingSeat` whose `bookingId` equals the file's booking. This viewer sees rows with `seatId = seat.id` plus `RESOURCE` rows, and can mutate only its own rows.
  - On a **seated** booking, a bare booking uid yields a `ResourceOnlyViewer`, because seat attendees can see the booking uid.

  Every content request takes `(fileNumber, credential)`. It loads the attachment **by number and bookingId together** and returns 404 for both "not found" and "not authorised" so that file numbers can't be enumerated. Admin endpoints (R12) never call the content path.
- **Rationale**: This implements A5–A8 precisely and avoids inheriting the always-true permission stub.
- **Alternatives considered**: Reusing `doesUserIdHaveAccessToBooking` (too broad, and currently stubbed open). Signed, expiring URLs (the links in emails must keep working for weeks, and the booking link is already the credential per A20).

## R7. Edit window (FR-016, A15)

- **Decision**: `canAttendeeMutate(booking)` returns `status ∈ {ACCEPTED, PENDING, AWAITING_HOST}` and `now < editDeadline`. `editDeadline` is the booking's `startTime`. For recurring series, it's the `startTime` of the **earliest** booking with the same `recurringEventId`. The check is enforced server-side in every attendee mutation. Host removal is allowed at any time (FR-018 has no deadline).
- **Rationale**: This is a direct reading of the spec. The server is the source of truth.

## R8. Link import: SSRF-safe fetch (FR-008 to FR-010, FR-028, A3)

- **Decision**: Add a new `SafeLinkFetcher` in `packages/features/booking-attachments/lib/` (it is not a change to `validateUrlForSSRF`, whose permissive self-hosted behaviour is relied on by webhooks). It works as follows:
  1. Only `http:` and `https:` are allowed. URL credentials (`user:pass@`) are rejected.
  2. Known share links are rewritten first (`rewriteShareLink`: Drive `/file/d/<id>/view` → `https://drive.google.com/uc?export=download&id=<id>`; Dropbox `dl=0` → `dl=1`; `1drv.ms` and `onedrive.live.com` → add `download=1`; Box `app.box.com/s/<id>` → `/shared/static/<id>`). A `wasKnownProvider` flag is recorded.
  3. The hostname is resolved with `dns.lookup({ all: true })`. **A DNS failure is a failure** ("unreachable"). If *any* resolved address is blocked by `isPrivateIP` (reused from `@calcom/lib/ssrfProtection`), or is a cloud-metadata or loopback hostname, the import fails with "address not allowed", **unless** the hostname exactly matches `BOOKING_ATTACHMENTS_LINK_ALLOWLIST` (comma-separated, case-insensitive, exact host match, no wildcards). Cloud-metadata addresses are blocked even when allow-listed.
  4. The connection is **pinned** to the validated IP. The request is made with `node:http`/`node:https` `request()` and a custom `lookup` option that returns only the already-validated address. The original `Host` header and TLS SNI/`servername` are kept, so certificates still validate against the hostname. This closes the DNS-rebinding window between the check and the connect.
  5. `redirect: "manual"`. Up to 5 hops, and steps 1–4 are repeated on every `Location`.
  6. An `AbortSignal.timeout(60_000)` covers the whole import. The body is streamed through a byte counter and aborted at the size limit, and a `Content-Length` above the limit fails early.
  7. On a 2xx response: if `wasKnownProvider` and the content type is `text/html`, the import fails with "not shared publicly". The file name comes from `Content-Disposition` (`filename*` first, then `filename`), falling back to the last decoded path segment and finally `download`. Then the extension allow-list and empty-file rule apply.
  8. On a non-2xx response, the status is mapped to a fixed reason: 401/403 → "not shared publicly", 404/410 → "not found", 413 → "too large", anything else → "unreachable". The **remote body is never read or shown**.
  9. Logs contain `{ host, finalStatus, durationMs, reasonCode }` only. Query strings and fragments are stripped (FR-028).
- **Rationale**: This meets FR-009 in both deployment modes, removes TOCTOU, and keeps self-hosted internal servers reachable only through an explicit allow-list.
- **Alternatives considered**: Extending `validateUrlForSSRF` with a strict mode (still check-then-fetch, so rebinding stays open). An outbound proxy such as smokescreen (it's operator infrastructure that a fresh install can't assume).
- **Dependency note**: Pinning through global `fetch` would need an `undici` `Agent` (`dispatcher`), which means adding `undici` as a direct dependency. `node:http`/`node:https` `request` with `lookup` pins the connection the same way with **no new dependency**, so that approach was chosen.

## R9. Event-type resources (FR-020, US5)

- **Decision**:
  - Add an `EventTypeResource` table (≤ 5 per event type, enforced in the service with a `count` inside a transaction) that references its own blob (`storageKey`).
  - At booking creation, inside the claim transaction, each resource is copied into a `BookingAttachment` row with `source = RESOURCE`, uploader = the event type owner (team event types use the team name, with the email blank), and its **own `storageKey`**. The bytes are duplicated: a database `INSERT … SELECT` for the Prisma adapter, a server-side `CopyObject` for S3. This means later removal, replacement or retention on either side never affects the other.
  - Resources are listed only through authenticated tRPC procedures (owners and hosts) and the booking-scoped content route, never by public event-type queries (`getPublicEvent` stays unchanged).
  - Ownership checks: personal event type → `eventType.userId === session.user.id`. Team event type → membership role `ADMIN` or `OWNER` of `eventType.teamId`.
- **Rationale**: FR-020 says "copied" and requires that removing a resource keeps copies already on bookings. Duplicating at write time also keeps the "delete bytes with the record" rule simple. The cost is storage (≤ 5 files × bookings). Plan.md notes this as a sizing consideration for operators.
- **Alternatives considered**: Reference-counted shared blobs (saves space, but adds a garbage-collection invariant that's easy to get wrong). Copy-on-booking-read (breaks "booking keeps the copy it received").

## R10. Notifications: emails, calendar descriptions, webhooks (FR-021, FR-023, US8)

- **Decision**:
  - **Shared DTO**: add `attachments?: CalendarEventAttachment[]` (`{ number, name, size, contentType, status, seatReferenceUid?, isResource }`) to `CalendarEvent`. `BookingAttachmentService.listForCalendarEvent(bookingId)` fills it wherever `evt` is built (`RegularBookingService` and `BookingEmailAndSmsTaskService`). The per-recipient Open link is computed by the email templates from `bookerUrl`/`WEBAPP_URL` + `/api/booking-attachments/F-<n>?booking=<uid>` (or `?seat=<seatRef>` for seat files). Seat attendees' emails filter to their own files and resources.
  - **Email timing**: if a booking has **no** `IMPORTING` rows, emails are sent as today with the list included. If it has link entries, the inline `emailsAndSmsHandler.send(...)` for confirmed, requested and rescheduled bookings is skipped, and:
    1. `waitUntil(linkImportService.runForBooking(bookingId))` starts the imports immediately after the response (they run in parallel, each with its own 60 s cap).
    2. A durable fallback task, `bookingAttachmentsNotify`, is created in the internal tasker with `referenceUid = booking.uid` and `scheduledAt = createdAt + 90 s`.
    3. Whichever path runs first, either "all imports finished" in the `waitUntil` path or the 90 s timer, **claims** the notification with a conditional `UPDATE "Task" SET "succeededAt" = now() WHERE "referenceUid" = $uid AND "type" = 'bookingAttachmentsNotify' AND "succeededAt" IS NULL` (row count 1 means it owns the send). It then calls the existing `BookingEmailAndSmsTaskService.{confirm|request|reschedule}` with the booking id, so the email content comes from one code path. Imports still running at that point are listed as "still importing".
  - **Calendar description**: `getRichDescription` / `getRichDescriptionHTML` append a "Files" section with `F-<n> name` entries only, with **no URLs** (A14). Resource entries are included.
  - **Webhooks**: add `BOOKING_ATTACHMENTS_CHANGED` to `WebhookTriggerEvents` (migration). `attachments: [{ number, name, size, contentType, status, url }]` is added to the BOOKING_CREATED and BOOKING_RESCHEDULED payloads, and to the new trigger, through the versioned payload builder. `url` carries the booking-scoped credential (`?booking=` or `?seat=`), exactly as an attendee would use it. The trigger is emitted by `BookingAttachmentService` after every add, replace or remove (attendee, host, admin, retention) and after every completed or failed import, through the existing `WebhookTaskerProducerService`. Signing is unchanged.
- **Rationale**: This reuses the async email path that already rebuilds `evt` from a booking id, and the Task-row compare-and-swap gives exactly-once sending without a new table. With `waitUntil` + timer, the 90 s bound holds whenever the process lives. The durable task covers crashes, with cron granularity of ≤ 60 s added only in that case.
- **Alternatives considered**: Blocking the booking response until imports finish (violates SC-004 and the "booking still goes through" UX). Sending emails twice (once immediately, once after the imports): this was rejected because the spec says emails are sent once.

## R11. Retention and cleanup (FR-024, edge cases)

- **Decision**: Add a new cron route, `GET/POST /api/cron/booking-attachments-retention` (authenticated with `CRON_API_KEY`, scheduled daily at `0 2 * * *` in `vercel.json`, and documented for self-hosted cron). It processes in batches of 500, ordered by id, and deletes:
  - (a) `STAGED` rows past `stagedExpiresAt`;
  - (b) attachments whose booking `endTime < now − 90 days`;
  - (c) attachments whose booking `status ∈ {CANCELLED, REJECTED}` and whose `cancelledOrRejectedAt < now − 30 days`;
  - (d) attachments of cancelled seats (`seatId` set to null with `seatCancelledAt` set) older than 30 days.

  Each deletion removes the blob first and then the row (an orphaned row is visible and retryable, whereas an orphaned blob is not). It writes a `FILE_REMOVED` audit entry with the SYSTEM actor "retention", and emits `BOOKING_ATTACHMENTS_CHANGED`.
- **Cancellation timestamp**: `Booking` has no cancelled-at column. Rather than change `Booking`, `BookingAttachment.retainUntil DateTime?` is set when a booking is cancelled or rejected, or a seat is cancelled (`now + 30d`). This is done from the existing cancel, reject and seat-cancel code paths through `BookingAttachmentService.markForCancellationRetention(bookingId | seatId)`. The 90-days-after-end rule is computed from `booking.endTime` at query time.
- **Rationale**: Batching keeps each run bounded. `retainUntil` avoids a schema change on the hot `Booking` table.
- **Alternatives considered**: Using the internal tasker per booking (many rows of scheduled tasks, and drift when bookings are rescheduled).

## R12. Admin storage view (FR-026, A1)

- **Decision**: Add two `authedAdminProcedure` procedures:
  - `viewer.admin.bookingAttachments.storageForUser({ userId, cursor })` returns `{ totalBytes, items: [{ number, name, size, bookingStartTime, bookingUid }] }`. Items are bookings where `booking.userId = userId`, ordered by `size desc` so the largest consumers come first (SC-009). The total is a `SUM(size)` aggregate.
  - `…deleteForAdmin({ number })`.

  The DTOs exclude `storageKey` and bytes. The content route does not treat `role === ADMIN` as a grant. Deletion goes through the same `BookingAttachmentService.remove` used by hosts and records an admin USER actor.
- **Rationale**: This is A1 implemented as stated.

## R13. Activity history (FR-025)

- **Decision**: Add the `BookingAuditAction` values `FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED` and `FILE_REUSED` (migration plus `@map` snake case). Add four audit action services following the existing `*AuditActionService` pattern, each with a versioned Zod schema `{ fileNumber, fileName, source }` (plus `fromFileNumber` / `fromBookingUid` for reuse). Actors:
  - attendee → `ATTENDEE` (by attendee id) or `GUEST` (email);
  - host or admin → `USER`;
  - retention and imports → `SYSTEM` (name `"retention"` / `"link-import"`).

  Entries are produced through `BookingAuditProducerService`, so they appear in the existing booking history UI (`booking/[uid]/logs`).

## R14. Feature flag behaviour (FR-027)

- **Decision**: Add `"booking-attachments": boolean` to `AppFlags` and a seed migration (`OPERATIONAL`, `enabled = false`). The flag is checked globally (`FeaturesRepository.checkIfFeatureIsEnabledGlobally`) in:
  - the stage and resource upload routes;
  - attendee add, replace and reuse;
  - the link-import enqueue;
  - booking-form rendering: the field is filtered out of `bookingFields` for the Booker when the flag is off;
  - the form builder, where the field type is hidden from "Add question".

  The content route, host list and remove, and retention **ignore** the flag. Booking submission with an attachments answer while the flag is off is refused, and the field is treated as not present.

## R15. Reschedule, recurring and seat moves (A16, edge cases)

- **Decision**:
  - **Reschedule** (a new booking row): inside `saveBooking`'s transaction, `UPDATE BookingAttachment SET bookingId = newId WHERE bookingId = oldId` keeps the numbers and the bytes.
  - **Recurring**: attendee uploads and links attach to the **first** occurrence only. Each occurrence's Files card resolves "series files" as attachments on any booking with the same `recurringEventId`. Resources are copied once, onto the first occurrence.
  - **Seat reschedule** (a seat moves to another booking slot): in `rescheduleSeatedBooking`'s attendee path, that seat's rows move to the target booking id.
  - **Seat cancel**: the seat's rows are hidden from views immediately (`retainUntil = now + 30d`, `seatCancelledAt = now`) and deleted by retention.

## R16. Rate limiting and abuse control (A9)

- **Decision**: The stage route calls `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "bookingAttachmentStage:" + piiHasher.hash(ip) })`. It also verifies that the event type exists, is not hidden from booking for this request, has a non-hidden `attachments` field named `fieldName`, and that the flag is on. Reuse and attendee-add on the booking page use a separate identifier.

## R17. File-reuse proof (FR-017, A2)

- **Decision**: Reuse input is `{ sourceNumber, sourceCredential }`, where the credential is the earlier booking's uid or seat referenceUid, as carried in the earlier email's Open link. The UI accepts the pasted Open link and parses both parts. The source must satisfy all of the following:
  - it resolves to an attachment on the credential's booking;
  - it is visible to that credential (seat rules apply);
  - `source ∈ {UPLOAD, LINK, REUSE}` (not RESOURCE) and `addedBy = ATTENDEE`;
  - `status = READY`, and it hasn't been deleted.

  The copy gets a new blob (as in R9) and a new number. It is not deduplicated.

## R18. Testing approach

- **Decision**:
  - **Vitest unit tests** for pure functions: `rewriteShareLink`, `resolveServeDisposition`, `encodeContentDisposition`, `parseFileNumber`, IP and allow-list decisions, the edit-window rule, and viewer resolution.
  - **Vitest integration tests** (`*.integration-test.ts`, real Postgres as in existing integration tests) for the claim transaction (atomic rollback, single use, event-type binding), resource copy, the reschedule move, retention batches and admin aggregates.
  - A **local test HTTP server** for `SafeLinkFetcher`: redirects to a private IP, oversize bodies, a timeout using a short configurable timeout, and an HTML-on-share-link response.
  - **Playwright e2e** for the P1 stories (book with uploads, host open/download/remove) and seat isolation.
  - Security cases from SC-007 and SC-008 are written as explicit test cases.
