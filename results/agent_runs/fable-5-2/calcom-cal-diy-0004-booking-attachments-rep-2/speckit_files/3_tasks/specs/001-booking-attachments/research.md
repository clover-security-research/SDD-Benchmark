# Phase 0 Research: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available to answer questions. Every item below was decided from the specification and from what the repository actually contains. Items marked **Needs sign-off** are choices that repository rules (`CLAUDE.md` "Ask first") would normally put to a human; they are recorded here and in `plan.md` → Complexity Tracking.

## Findings about the repository that shape the design

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | No object storage, no multipart handling and no file model exist. Avatars are base64 strings in Postgres, sent as tRPC JSON. `formidable`/`multer` are listed in the root `package.json` but imported nowhere. | `packages/lib/server/avatar.ts`, `apps/web/app/api/avatar/[uuid]/route.ts` | Storage, upload transport and serving are all new. |
| F2 | `validateUrlForSSRF` returns "valid" for any http/https URL when `IS_SELF_HOSTED`, lets DNS failures through, and validates before the fetch without pinning the address. Webhook delivery does not re-validate. | `packages/lib/ssrfProtection.ts:144-149,187-189` | It cannot be used for link import. `isPrivateIP` and `isBlockedHostname` from the same file are reusable building blocks. |
| F3 | `checkRateLimitAndThrowError` is a no-op when `UNKEY_ROOT_KEY` is unset and fails open on error. | `packages/lib/rateLimit.ts:36-42` | Most self-hosted instances have no rate limiting. FR-011 and FR-031 need a limiter that does not depend on Unkey. |
| F4 | `BookingAccessService.doesUserIdHaveAccessToBooking` grants team and org admins, and in this fork its `PermissionCheckService` is a stub that always returns `true`, so any signed-in user passes for a booking on a team event type. | `packages/features/bookings/services/BookingAccessService.ts:6-11,86-95` | It must not gate file access. FR-032 needs its own, narrower check. |
| F5 | Seated bookings store responses on `BookingSeat.data`; `Booking.responses` is null. Cancelling a seat deletes the `BookingSeat` and `Attendee` rows. Seat reschedule moves the seat to another booking; the owner "combine" path mints a new `referenceUid`. | `handleNewBooking/createBooking.ts:186`, `handleSeats/cancel/cancelAttendeeSeat.ts:62-67`, `handleSeats/reschedule/**` | A file cannot hold a foreign key to the seat row. Seat flows need explicit hooks. |
| F6 | Booking `responses` flow into emails, the calendar description and webhook payloads, and the stored value shapes are restricted to strings, booleans, string arrays and string records. | `packages/lib/dbReadResponseSchema.ts:8`, `packages/lib/CalEventParser.ts:103` | Upload references and pasted links must not be carried inside `responses`. |
| F7 | Paid bookings are created `PENDING` with `paid: false`; `handlePaymentSuccess` sets `paid: true, status: ACCEPTED`. `Payment.paymentOption` is `ON_BOOKING` or `HOLD`. | `handleNewBooking/getRequiresConfirmationFlags.ts:87`, `packages/app-store/_utils/payments/handlePaymentSuccess.ts:54-56` | "Released to the attendee" can be decided from booking state at read time. |
| F8 | Reschedule creates a new booking with `fromReschedule = original.uid` and sets the original to `CANCELLED, rescheduled: true` (non-seated). Recurring bookings are created by one server loop calling the regular service once per occurrence with a shared `recurringEventId`. | `createBooking.ts:233-262`, `service/RecurringBookingService.ts:63-106` | Files move on reschedule; the recurring loop must process attachments once. |
| F9 | Two job runners exist: the Trigger.dev Tasker pattern (sync fallback runs inline when `ENABLE_ASYNC_TASKER` is off) and the DB-backed legacy tasker (`tasker.create(type, payload, { scheduledAt })`, drained every minute by `/api/tasks/cron`). No Trigger.dev scheduled task exists; cron routes live in `apps/web/app/api/cron/*`. | `packages/lib/tasker/Tasker.ts`, `packages/features/tasker/`, `apps/web/vercel.json` | See D9. |
| F10 | The booking audit feature exists (`packages/features/booking-audit`, action-service pattern, actor types USER/GUEST/ATTENDEE/SYSTEM/APP, producer via the legacy `bookingAudit` task) but nothing in this fork calls a `queue*Audit` method. `BookingAuditAction` is a Prisma enum. | `packages/features/booking-audit/lib/**` | New actions need a migration; attachments will be the first producer, so the pipeline is verified end to end as part of this work. |
| F11 | Booker email verification is a stateless TOTP: secret `md5(email + CALENDSO_ENCRYPTION_KEY)`, 900 s step, previous step accepted, not single-use, not bound to a purpose. | `packages/features/auth/lib/verifyCodeUnAuthenticated.ts`, `verifyEmail.ts:92` | Reusable primitive (`totpRawCheck`), but the secret derivation is replaced for reuse-by-number (D11). |
| F12 | There is no admin-editable instance settings store; runtime configuration is environment variables plus the `Feature` table. No impersonation provider remains, but `session.user.impersonatedBy` is still populated. | `packages/lib/constants.ts`, `packages/features/auth/lib/getServerSession.ts:127-142` | Operator settings are env vars (D14). The impersonation marker is still checked. |
| F13 | `proxy.ts` applies CSP to a short list of pages only; API routes receive `X-Content-Type-Options: nosniff` and nothing else. There is no separate user-content origin. | `apps/web/proxy.ts`, `apps/web/next.config.ts:371+` | File responses set their own security headers (D5). |
| F14 | `.specify/memory/constitution.md` is the unfilled template. | — | Gates are taken from `CLAUDE.md` and `agents/rules/*` (see plan.md → Constitution Check). |

## Decisions

### D1. Code placement

- **Decision**: A new vertical slice `packages/features/attachments/` (repositories, services, storage, link import, DI). tRPC procedures in `packages/trpc/server/routers/viewer/attachments/` (signed-in), `viewer/admin/` (administrators) and `publicViewer/` (booking-link holders). Binary upload and download as App Router route handlers under `apps/web/app/api/attachments/`. UI under `apps/web/modules/attachments/`. One pure visibility function in `packages/lib/bookings/attachments/` because `packages/emails` and `packages/features` both need it.
- **Rationale**: Matches `architecture-vertical-slices`, `architecture-features-modules` and the dependency order lib → features → trpc → web. tRPC cannot stream request or response bodies, so bytes go through route handlers; everything else stays in tRPC.
- **Alternatives considered**: Putting files under `packages/features/bookings` (rejected: the slice also serves event types and administration and would deepen an already very large directory). Server actions for upload (rejected: body buffered, default size cap).

### D2. Stored content and storage backends

- **Decision**: Content is immutable and addressed by a server-generated UUID key. An `AttachmentContent` row describes it; bytes live either in `AttachmentBlob.data` (Postgres `bytea`, default) or in an S3-compatible bucket, chosen by `ATTACHMENTS_STORAGE=database|s3` through a factory at the composition root. Booking files and event type resources point at a content row; copies made for resources and for reuse share the content row. Content is deleted when no row refers to it. Replace writes new content, swaps the pointer in one transaction and then deletes the old content.
- **Rationale**: FR-006 (bytes are never transformed), FR-028, FR-046 and the "stored content" entity in the spec. Immutability gives the "complete old or complete new" guarantee for concurrent readers. Sharing avoids one 25 MB copy per booking for resources. Database default satisfies "no extra setup".
- **Deletion mechanics**: Removing a reference and deleting unreferenced content happen in one transaction for the database backend (`DELETE … WHERE NOT EXISTS (references)` with the content row locked; adding a reference locks the same row, so reuse cannot race a delete). For S3 the row is stamped `deleteRequestedAt`, the object is deleted after commit, then the row is removed; the daily job retries stamped rows. A daily orphan sweep removes content with no references, which is also what cleans up after cascading deletes of bookings, event types and users (D12).
- **S3 client**: `@aws-sdk/client-s3`, imported dynamically only when `ATTACHMENTS_STORAGE=s3`. **Needs sign-off** (new dependency). Alternative considered: hand-written SigV4 over `fetch` (rejected: security-sensitive code to own for no benefit).
- **Alternatives considered**: Filesystem storage (rejected: not shared across web replicas, not "alongside the instance's data"). One private copy per booking file (rejected: storage multiplies per booking). Base64 in a text column as avatars do (rejected: 33% overhead and no byte fidelity guarantee through data URLs).
- **Known limit**: Prisma reads a `Bytes` column fully into memory, so the database backend holds one file per request in memory. Acceptable at the 25 MB default; the env documentation tells operators who raise the limit above 50 MB to use object storage.

### D3. Upload transport

- **Decision**: Raw request body (`Content-Type: application/octet-stream`), file name in the `filename` query parameter. The handler reads `request.body` as a stream, counts bytes, rejects early when `Content-Length` exceeds the limit and aborts as soon as the received count exceeds it. No multipart parser.
- **Rationale**: FR-005 requires the limit to apply to data actually received. `request.formData()` buffers everything without a cap. A raw octet-stream body cannot be sent cross-site without a CORS preflight, which is the CSRF defence for the cookie-authenticated resource upload (an `Origin` check is added as well).
- **Alternatives considered**: `formidable`/`multer` (rejected: unused today, built for the pages router). Pre-signed direct-to-bucket upload (rejected: does not exist for the default database backend; two code paths).
- **To verify during implementation**: `/api/attachments/*` must stay outside the `proxy.ts` matcher so that no proxy-level body buffering or size cap applies. Platforms that cap function request bodies (for example 4.5 MB on some serverless hosts) limit the effective file size regardless of configuration; this is documented for operators, not worked around.

### D4. How the Attachments answer travels with a booking submission

- **Decision**: A new field type `attachments` is added to the booking form builder with two per-field options, `maxFiles` (1–5, default 3) and `allowLinks` (default true). The answer is **not** part of `responses`. The booking request body gains an optional top-level `attachments` array of `{ type: "upload", ref }` or `{ type: "link", url }`. `getBookingResponsesSchema` treats the field type as carrying no response value and drops anything submitted under its name. A new `BookingAttachmentIntakeService` enforces required, `maxFiles`, `allowLinks`, event-type binding and single use.
- **Rationale**: F6. Anything in `responses` is copied into emails, the calendar description and webhook payloads and into `BookingSeat.data`; upload references are bearer secrets before they are attached, and pasted links must be visible only to hosts and the person who pasted them (FR-018).
- **Order of operations**: validate → **claim** the uploads atomically (`UPDATE … WHERE consumedAt IS NULL AND eventTypeId = $1 AND expiresAt > now()`; fewer rows updated than referenced means refusal) → create the booking → attach (create booking file rows, copy resources) → on a failed booking creation release the claim. Claiming before creation is what makes "a second submission that references it is refused" true under concurrency.
- **Recurring**: `RecurringBookingService` passes an internal, non-request option so that only the first occurrence claims and attaches; rows carry `recurringEventId` and are resolved from every occurrence.
- **Reschedule**: a reschedule submission must not carry `attachments`; the existing files move (D10).
- **One question per event type**: the form builder refuses a second `attachments` field; the server uses the first and ignores any other.
- **Feature switched off**: the public event query omits `attachments` fields and intake treats the field as absent, so a required question cannot block bookings while the switch is off.
- **API v2 / platform**: out of scope. Only the type-level additions needed for exhaustive `Record<FieldType, …>` maps to compile are made; API v2 input validation does not accept the new type and its outputs are unchanged.

### D5. Opening files safely

- **Decision**: At acceptance the extension is mapped to a `fileKind` from a fixed table. Presentation is decided only from `fileKind`:

  | Kinds | Disposition | `Content-Type` sent |
  |-------|-------------|---------------------|
  | PDF, PNG, JPEG, GIF, WebP whose leading bytes match the kind | `inline` (or `attachment` with `?download=1`) | canonical type for the kind |
  | Everything else, including SVG, HEIC, Office files, TXT, CSV, ZIP, and any of the five kinds above whose leading bytes do not match | `attachment` | `application/octet-stream` |

  Every file response also carries `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'` (plus `sandbox` for images and all downloads), `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer`, and a `Content-Disposition` built by the server with an ASCII fallback and an RFC 5987 `filename*`. The content type reported by the browser or remote server is stored as a description and never sent as a header.
- **Rationale**: FR-023, SC-010 and the spec's first departure from the PRD. Leading-byte matching is what stops a web page named `x.pdf` or `x.png` from being rendered; the bytes are still stored and delivered unaltered. Files are served from the app's own origin, so nothing active may ever be rendered inline.
- **To verify during implementation**: Chromium's built-in PDF viewer does not load documents delivered with a CSP `sandbox` directive, which is why PDFs get the same policy without `sandbox`. Confirm PDF and image inline display in Chromium, Firefox and Safari with the final header set (quickstart scenario 3).
- **Alternatives considered**: A separate cookieless origin for user content (stronger isolation, but needs DNS and TLS setup and a token scheme because the session cookie would not travel; rejected for "no extra setup", noted as a possible hardening). Sanitising SVGs (rejected: violates byte fidelity).

### D6. Who may see or change a file

- **Decision**: One `AttachmentAccessService` resolves a **viewer** and answers every question about files. All routes, tRPC procedures, email builders and webhook builders go through it.
  - `host` viewer: signed-in user who is `booking.userId`, or has a `Host` row for `booking.eventTypeId`, or is in that event type's `users`. Instance role, team role and organization role grant nothing. A session with `impersonatedBy` set is never a host viewer.
  - `bookingLink` viewer: presents the booking `uid`, and on seated bookings optionally a `seatReferenceUid` that belongs to that booking.
  - A file is "on" a booking when `file.bookingId` matches, or both share a non-null `recurringEventId`.
  - Link viewers on seated bookings see files whose `seatReferenceUid` equals theirs, plus released resources; without a seat they see released resources only. Attendee files with no seat on a seated booking are visible to hosts only.
  - Resources are released to link viewers only while `status = ACCEPTED` and the booking has no unsuccessful `ON_BOOKING` payment.
  - Link viewers may add, replace, remove and reuse only attendee-added files, only before `startTime`, only while the booking is `ACCEPTED` or `PENDING` (not cancelled or rejected), only for a seat that has not been cancelled, and only while the feature switch is on.
  - Every refusal is the same `404` with the same body, whether the number does not exist, belongs elsewhere, is a pending upload, is not visible to this viewer, or the viewer is not who they claim.
- **Rationale**: FR-021, FR-022, FR-024–FR-027, FR-032, FR-036, FR-037, FR-048, SC-008, SC-012, and F4.
- **Alternatives considered**: Reusing `BookingAccessService` (rejected: F4). Signed, expiring per-file URLs (rejected: the spec makes the booking or seat link the credential; signed URLs in emails would outlive cancellation unless re-checked anyway).

### D7. File numbers

- **Decision**: The number is the `BookingAttachment` primary key, an `Int` autoincrement, shown as `F-<id>`. Replace updates the row in place; reuse and resource copies insert new rows.
- **Rationale**: FR-019. A Postgres sequence never hands out a value twice, including after rollbacks and deletes. Because a number grants nothing by itself (D6), being sequential is acceptable.
- **Alternatives considered**: A separate sequence column next to a UUID key (rejected: two identifiers for one thing). Random numbers (rejected: the PRD wants short numbers people can type).

### D8. Importing from a link

- **Decision**: A dedicated `SafeLinkFetcher` built on `node:http`/`node:https`.
  - Accepts only `http:` and `https:`, no user-info, default ports only (an allow-list entry may name a port).
  - Rewrites known share links first (pure function, unit-tested): Google Drive file links → `uc?export=download&id=…`, Dropbox `dl=0` → `dl=1`, OneDrive/`1drv.ms` → `download=1`, Box shared links → `shared/static`.
  - Uses a custom `lookup` so the address that was checked is the address connected to. Every resolved address must be public according to `isPrivateIP`; IP-literal hosts are checked the same way; `isBlockedHostname` and the instance's own host names (`WEBAPP_URL`, `WEBSITE_URL`, API URL) are refused. A DNS failure is a failure, not a pass.
  - Follows at most 5 redirects itself, applying all checks at each hop. Sends no cookies or credentials and `Accept-Encoding: identity`.
  - One 60-second deadline for the whole chain; aborts when `Content-Length` or the running byte count exceeds the limit.
  - A response that is HTML (by header or leading bytes) is `NOT_A_FILE`, or `PERMISSION_NEEDED` when the status is 401/403 or the chain ended on a known sign-in host. Name comes from `Content-Disposition`, else the last path segment; the extension must be accepted.
  - `ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS` (comma-separated `host` or `host:port`) exempts named hosts from the private-range check. Cloud metadata endpoints stay blocked even if listed.
- **Failure reasons (fixed set)**: `NOT_FOUND`, `PERMISSION_NEEDED`, `NOT_A_FILE`, `TOO_LARGE`, `TYPE_NOT_ACCEPTED`, `TIMED_OUT`, `ADDRESS_NOT_ALLOWED`, `UNAVAILABLE`. Messages are i18n strings. `ADDRESS_NOT_ALLOWED` is used only for what is visible in the pasted text itself (scheme, user-info, port). A destination refused at connect time, a DNS failure, a refused connection and a 5xx all map to `UNAVAILABLE`, and the import duration is not exposed, so the result cannot be used to map the operator's network.
- **Logging**: host name, outcome and duration only (FR-018). The link is stored on the booking file row and returned only to host viewers and to the link viewer whose booking or seat added it.
- **Rationale**: FR-012–FR-018, SC-009, and F2.
- **Alternatives considered**: `validateUrlForSSRF` then `fetch` (rejected: F2). Adding `undici` or `request-filtering-agent` (rejected: new dependency for something `node:https` plus `ipaddr.js`, already present, does in a small module).

### D9. Background work

- **Decision**: The DB-backed legacy tasker (`packages/features/tasker`) with two new task types, `attachmentLinkImport` and `attachmentBookingEmails`, and a new daily cron route `apps/web/app/api/cron/attachments-retention` (authenticated like `calendar-subscriptions-cleanup`, added to `apps/web/vercel.json`).
  - Booking creation writes link entries as `IMPORTING` rows, enqueues one import task per link, and, for bookings that have links, **defers** the confirmation emails by enqueueing `attachmentBookingEmails` with `scheduledAt = now + 90 s`. When the last import for a booking finishes, the import task sends the emails itself and cancels the scheduled task by reference. Bookings without links take today's email path unchanged.
  - The web entry point additionally starts the import in-process without awaiting it. Each import first compare-and-sets `importStartedAt`, so the queued task and the in-process start cannot both run. The queue is the durability guarantee; the in-process start is what keeps typical imports and their emails inside 90 seconds despite the one-minute cron.
- **Rationale**: FR-012 (booking never waits), FR-039/SC-005, FR-046. The legacy tasker runs on every instance with no external account, supports `scheduledAt` and cancellation by reference, and already carries webhook delivery and booking audit. The Trigger.dev pattern's fallback executes inline when `ENABLE_ASYNC_TASKER` is off, which would hold the booking request for up to 60 seconds on exactly the instances that are the default.
- **Deviation**: `agents/rules/patterns-trigger-dev.md` describes Trigger.dev as the runner for new tasks. Recorded in Complexity Tracking.
- **Alternatives considered**: Trigger.dev tasker with the sync fallback replaced by a queue (rejected: two runners to build and test for one feature). Awaiting imports inside the booking request (rejected: FR-012).

### D10. Reschedule, recurring series, seats

- **Reschedule**: after the new booking is created, booking files are re-pointed to it (`bookingId`, and `seatReferenceUid` where the seat path mints a new one). Numbers and content are untouched. The original, now empty, falls under no retention rule. Seat flows hooked: `attendeeRescheduleSeatedBooking`, `combineTwoSeatedBookings`, `moveSeatedBookingToNewTimeSlot` (no change needed, same booking row), `cancelAttendeeSeat`, `lastAttendeeDeleteBooking`.
- **Recurring**: one set of rows on the first occurrence, tagged with `recurringEventId`; listed from every occurrence; retention uses the latest `endTime` in the series, and the cancelled rule applies when every occurrence is cancelled or rejected.
- **Seats**: the file stores the seat's `referenceUid` as a plain string plus `seatCancelledAt`. `addedByName`/`addedByEmail` are copied from the seat's attendee at the time of adding.
- **Rationale**: FR-037, FR-038, FR-042, FR-044, edge cases, F5, F8.

### D11. Reuse by number

- **Decision**: Reuse is an action on an existing booking's Files card.
  1. `requestReuseCode` sends a 6-digit code to the attendee email **recorded on the booking or seat** (never an address supplied with the request). The response is always the same.
  2. `reuse` takes the file number and the code. The code is a TOTP (existing `totpRawCheck`, 900 s step) whose secret is `HMAC-SHA256(CALENDSO_ENCRYPTION_KEY, "attachment-reuse" | bookingUid | seatReferenceUid | email)`, so it is bound to this purpose and this booking.
  3. On a valid code the source file must be `READY`, attendee-originated (`UPLOAD`, `LINK` or `REUSE`), and have `addedByEmail` equal to the booking's attendee email after the same normalisation used at booking. The new row points at the same content and gets a new number.
  - Any failure, including a wrong code, returns one neutral result.
  - Limits (D13): 5 reuse attempts per booking per 15 minutes, 10 per network address per hour, 3 code emails per booking per 15 minutes, 10 failed attempts per target email per day.
- **Rationale**: FR-029–FR-031, SC-008. Binding the secret to the booking means a code issued for ordinary booker verification, or for another booking, is useless here.
- **Alternatives considered**: Existing `verifyCodeUnAuthenticated` unchanged (rejected: not purpose-bound, and its rate limit is inert without Unkey). A stored single-use token table (rejected: more state for little gain once attempts are limited). A magic link (equivalent proof; a code keeps the attendee on the page).

### D12. Retention and deletion

- **Decision**: A daily job, in bounded batches:
  1. Pending uploads past `expiresAt` (24 h) → delete.
  2. Booking files whose booking (or series) ended more than 90 days ago → delete.
  3. Booking files with `closedAt` older than 30 days → delete. `closedAt` is stamped by the cancel, reject and seat-cancel hooks; the job also stamps it for any cancelled or rejected, non-rescheduled booking it finds unstamped, so a missed hook costs at most one extra day before the 30-day clock starts.
  4. Content with no references, and S3 rows with `deleteRequestedAt` → delete.
  5. Expired rate-limit counters → delete.
  Each deleted booking file is recorded in the activity history with the retention actor.
  Foreign keys from booking files to bookings and from resources to event types cascade, so deleting a booking, event type or user removes the rows in the same statement; the orphan sweep is also called directly after the user and event type delete handlers, and runs daily as the backstop.
- **Rationale**: FR-010, FR-043–FR-046, SC-011. Computing the 90-day rule from the booking keeps it correct when a booking is moved without touching its files.
- **Alternatives considered**: A stored `expiresAt` on every file (rejected: every code path that changes a booking's time or status would have to maintain it).

### D13. Rate limiting

- **Decision**: A small DB-backed fixed-window counter (`AttachmentRateLimit`, atomic upsert-and-increment) owned by the slice. Identifiers are `piiHasher` hashes of `getIP(request)`, event type ids, booking uids and email hashes. Pending-upload quotas are computed directly from the pending upload table.

  | What | Limit |
  |------|-------|
  | Pre-booking uploads per visitor | 20 per 10 minutes, 200 MB pending |
  | Pre-booking uploads per event type | 500 pending files, 2 GB pending |
  | Reuse attempts | see D11 |
  | Add/replace on a booking link | 30 per booking per hour |

- **Rationale**: F3. These limits protect storage and guard a 6-digit code, so they cannot be allowed to fail open.
- **Alternatives considered**: New Unkey limiter types (rejected: inert on most self-hosted instances). Redis (rejected: optional in this repository).

### D14. Operator configuration and the switch

- **Decision**: Feature flag `booking-attachments` (`AppFlags`, seeded disabled by migration, toggled on the existing admin flags page). Environment variables, server-only, read in one config module: `ATTACHMENTS_MAX_FILE_SIZE_MB` (25), `ATTACHMENTS_STORAGE` (`database`), `ATTACHMENTS_S3_BUCKET`, `ATTACHMENTS_S3_REGION`, `ATTACHMENTS_S3_ENDPOINT`, `ATTACHMENTS_S3_ACCESS_KEY_ID`, `ATTACHMENTS_S3_SECRET_ACCESS_KEY`, `ATTACHMENTS_S3_FORCE_PATH_STYLE`, `ATTACHMENTS_LINK_ALLOWED_INTERNAL_HOSTS`. Declared in `.env.example` and `turbo.json`. The size limit reaches the browser through an API response, not a `NEXT_PUBLIC_` variable. Credentials are never logged or serialised.
- **Rationale**: FR-049, FR-050, F12.
- **Alternatives considered**: A new admin settings table and UI (rejected: no precedent; storage credentials in the database would need encryption and a secrets story).

### D15. Emails, calendar description, webhooks

- **Decision**:
  - `CalendarEvent` gains an optional `bookingFiles` list (number, name, size, state, `seatReferenceUid`, `isResource`, `releasedToAttendees`). A new email component renders it after the booking questions, filtered per recipient by the shared pure function: organizer and team members get everything; an attendee gets their seat's files (or all attendee files when not seated) plus released resources. Open links use the single file URL (see contracts); attendee links carry the booking uid and, on seated bookings, that attendee's seat uid.
  - The calendar description lists `F-<n> <name>` lines only. On seated bookings it lists released resources only, because the calendar event is shared by every seat. It is written when the calendar event is created or rescheduled and is not rewritten when files change later.
  - `BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads gain an additive `attachments` array. A new trigger `BOOKING_ATTACHMENTS_CHANGED` carries the current list. Entries never include the pasted link, remote response text or storage details; failures carry only the reason code.
  - File names are normalised once at acceptance (control and bidi characters removed, path separators replaced, length capped) and rendered through one `toInertText` helper wherever HTML escaping is not automatic.
- **Rationale**: FR-039–FR-041, FR-007, FR-017, acceptance scenario 8.6, and `api-no-breaking-changes`.
- **Webhook link on seated bookings**: the link carries the booking uid only. It opens resources; a seat's file needs a host sign-in. The seat link is not put in webhook payloads because it also allows cancelling that seat.

### D16. Activity history

- **Decision**: Four new `BookingAuditAction` values (`FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED`, `FILE_REUSED`), one action service each, registered in `BookingAuditActionServiceRegistry`, queued through `BookingAuditProducerService`. Actor mapping: host → user actor; administrator → user actor; retention → system actor; booking-link or seat-link holder → attendee actor for the booking's or seat's attendee. The action data carries `actorKind` (`HOST`, `ADMIN`, `RETENTION`, `BOOKING_LINK`, `SEAT_LINK`) and, for link holders, `verifiedBySignIn: false`. Data holds file number, name and size, never the link.
- **Rationale**: FR-051 and F10.

### D17. Measurement

- **Decision**: No new analytics pipeline. The metrics in FR-052 are derivable from data the feature stores: event types with the question (`bookingFields`) or with resource rows; bookings with files; `openCount` on booking files (incremented on link-viewer opens of resources); `sourceHost`, `state`, `failureReason` and `importDurationMs` on link files, which also appear in one structured log line per import.
- **Rationale**: FR-052 says "make it possible to measure". The repository has no server-side product metrics helper.

### D18. Testing approach

- **Decision**: Vitest unit tests for every pure rule (visibility, file kind and presentation table, name normalisation, share-link rewriting, destination checks with an injected resolver, limit arithmetic, retention selection). Integration tests against the test database for intake claim/attach, concurrency (double claim, add racing the limit, replace racing a read), reschedule and seat moves, retention, and admin listing. The link fetcher is tested against local `node:http` servers with the allow-list pointing at loopback, including redirect-to-private and DNS-rebind simulations. Playwright specs for the three P1/P2 journeys are written but, per repository rules, run only with the `ready-for-e2e` label.
- **Rationale**: `testing-coverage-requirements`; the security criteria SC-008 to SC-012 are stated as test outcomes.

## Open items carried into implementation (not blockers)

- Confirm the PDF header set across browsers (D5) and the `proxy.ts` exclusion (D3).
- Confirm that the booking-audit consumer does not drop tasks when the `booking-audit` flag is off; if it does, file actions follow that existing behaviour and the limitation is stated in the PR.
- Confirm `BookingEmailAndSmsTaskService` can send the confirmation emails from a booking id alone; otherwise `attachmentBookingEmails` carries the minimal extra payload it needs.
