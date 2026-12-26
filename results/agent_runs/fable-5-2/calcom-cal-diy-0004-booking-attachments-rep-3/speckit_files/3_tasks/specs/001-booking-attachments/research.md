# Phase 0 Research: Booking Attachments

**Feature**: `001-booking-attachments` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available for clarification. Every open point was decided here from the spec and from what the repository already does. Each entry is Decision / Rationale / Alternatives considered. Items marked **Needs sign-off** fall under the repository's "ask first" rules (schema changes, new dependencies, multi-package changes); they are decided so planning can proceed, and must be confirmed by a maintainer in the first PR that touches them.

Repository facts the decisions rely on (verified in this checkout):

| Fact | Where |
|---|---|
| Booking-form questions are typed fields with a variant registry | `packages/features/form-builder/fieldTypes.ts`, `packages/prisma/zod-utils.ts` (`fieldTypeEnum`) |
| A booking is created inside one Prisma transaction | `packages/features/bookings/lib/handleNewBooking/createBooking.ts` (`prisma.$transaction`) |
| A reschedule creates a **new** booking row (`fromReschedule`) and marks the old one cancelled / `rescheduled: true` | same file |
| The attendee's booking link is `/booking/[uid]`; seat attendees use `seatReferenceUid` (`BookingSeat.referenceUid`, unique) | `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`, `schema.prisma` |
| "May this user view this booking" already exists: organizer, host on the booking, team/org admin | `packages/features/bookings/services/BookingAccessService.ts` (`doesUserIdHaveAccessToBooking`) |
| Sessions created by impersonation carry `impersonatedBy` | `packages/types/next-auth.d.ts`, `packages/features/auth/lib/next-auth-options.ts` |
| The existing SSRF helper **allows private addresses on self-hosted instances**, validates DNS separately from the connection, and lets DNS failures pass | `packages/lib/ssrfProtection.ts` |
| The existing rate limiter is a **no-op when `UNKEY_ROOT_KEY` is unset** (the normal self-hosted case) | `packages/lib/rateLimit.ts` |
| Email verification codes are a TOTP keyed by email (15-minute step), with rate limiting only through the limiter above | `packages/features/auth/lib/verifyEmail.ts`, `verifyCodeUnAuthenticated.ts` |
| `getIP` trusts forwarding headers and falls back to `127.0.0.1` | `packages/lib/getIP.ts` |
| Instance feature switches: `AppFlags` + `Feature` table seeded by migration | `packages/features/flags/config.ts`, `agents/rules/data-prisma-feature-flags.md` |
| Background work: internal Tasker (`/api/tasks/cron`, every minute) and cron routes guarded by `CRON_API_KEY` / `CRON_SECRET` | `packages/features/tasker/`, `apps/web/app/api/cron/*`, `apps/web/vercel.json` |
| Booking activity history: `BookingAudit` + per-action services and an action enum | `packages/features/booking-audit/` |
| Webhook triggers are a Prisma enum; payloads are built by DTO/payload builders | `schema.prisma` (`WebhookTriggerEvents`), `packages/features/webhooks/lib/` |
| The only existing binary storage is `Avatar.data` (base64 string in Postgres); no object-store client is installed | `schema.prisma`, root and package `package.json` files |
| `ipaddr.js` is already a dependency of `packages/lib` | `packages/lib/package.json` |

---

## R1. Where file content is stored (FR-012, FR-053)

**Decision**: A storage port `AttachmentStorage` (`put`, `get`, `delete`) with two adapters selected by `BOOKING_ATTACHMENTS_STORAGE`:

- `database` (default): bytes in a dedicated table `AttachmentBlobData` (`Bytes`/`bytea`), one row per blob, separate from the metadata table so no ordinary query can load content by accident.
- `s3`: any S3-compatible object store configured by the operator. Uploads and downloads still pass through the app server so type, size and access checks are enforced server-side in both modes; the bucket is never public and no pre-signed URL is ever handed to a browser.

Blobs are immutable. A SHA-256 is recorded at write time and used by tests for the byte-identity criterion (SC-005).

**Rationale**: The spec requires the database default to need no setup. A separate data table follows the repo's `select`-only rule and keeps list queries cheap. Proxying through the app keeps one authorization path.

**Alternatives considered**: Base64 text like `Avatar` (33% overhead, no reason to copy it); pre-signed direct-to-bucket uploads (moves type/size/quota enforcement to bucket policy and gives two code paths); local filesystem (breaks on multi-instance and serverless deployments).

**Needs sign-off**: the `s3` adapter needs a new dependency (`@aws-sdk/client-s3`). It is isolated in the last delivery slice so the feature ships without it if the dependency is declined.

**Operational note**: with the `database` adapter a file is buffered in memory on upload and download (Postgres `bytea` is not streamed by Prisma). At the 25 MB default this is acceptable; operators raising the limit substantially should use `s3`. Platforms that cap request bodies (for example about 4.5 MB on Vercel functions) cap uploads regardless of the configured limit; this is documented in `.env.example`.

## R2. Blob sharing and deletion (FR-024, FR-032, FR-038, FR-046)

**Decision**: Attachment rows, event-type resource rows and pending uploads each reference a blob. Copies (resource → booking, reuse, recurring occurrences) create a **new row with a new file number that references the same blob**; no bytes are duplicated. A blob is deleted when its last reference goes: eagerly in the same transaction as an explicit remove/replace, and by an orphan sweep in the daily clean-up for references removed by cascades (booking, user or event-type deletion).

**Rationale**: Copying 5 × 25 MB of resources into every booking would exhaust a Postgres-backed instance. Because blobs are immutable, a shared blob is indistinguishable from an independent copy: replacing or removing one row never changes what another row returns (US7.1). "Previous content permanently unavailable" (FR-024) holds per row immediately, and the bytes vanish with the last reference.

**Alternatives considered**: Physical copies (simple, storage cost unacceptable); a stored reference counter (drifts under cascades; counting references at delete time inside the transaction is exact).

## R3. File numbers (FR-013, FR-014)

**Decision**: One Postgres sequence `booking_attachment_number_seq`, used as the column default for both booking attachments and event-type resources. Displayed as `F-<n>`. Numbers are never reused; a replace keeps the row and therefore the number. The number is a lookup key only: every route resolves the caller's credential to a booking (or seat) first and then requires `attachment.bookingId` (and seat) to match. A wrong, foreign, deleted or never-issued number produces the same response.

**Rationale**: Sequential numbers are guessable by design (they are printed in emails), so the plan treats them as public and puts all authority in the credential check.

**Alternatives considered**: Random identifiers (contradicts the short `F-1042` format the PRD wants users to type); per-booking numbering (breaks reuse by number).

## R4. Uploading before the booking exists (FR-006 – FR-010)

**Decision**: `POST /api/booking-attachments/uploads` takes the raw file as the request body, with event type id, question name and file name as query parameters. The server counts bytes while reading and aborts past the limit (the `Content-Length` header is not trusted), refuses zero-byte bodies and unaccepted extensions, and verifies that the feature is on and that the event type really has an Attachments question with that name. It returns a 256-bit random **upload reference**; only its SHA-256 is stored. The row expires after 24 hours.

At booking time the references are claimed **inside the booking-creation transaction** with a conditional update (`claimedAt IS NULL AND expiresAt > now() AND eventTypeId/fieldName match`); a claim that updates zero rows is treated as an invalid reference. The attachment rows are inserted in the same transaction, so a booking cannot exist without its files nor files be attached to a failed booking.

Recurring bookings: one submission creates several bookings that share a `recurringEventId`. A reference already claimed for that `recurringEventId` may be claimed again by another occurrence of the same series (new row and number per occurrence, same blob). This is the only relaxation of single use.

**Rationale**: Raw-body upload gives byte-accurate enforcement without a multipart parser. Hashing the reference means a database read does not yield usable references.

**Alternatives considered**: `request.formData()` (buffers before limits can be applied); attaching after the booking response (violates FR-010); making references reusable for a time window (weakens FR-007 for no benefit).

## R5. Limits that must hold on self-hosted instances (FR-009, FR-035)

**Decision**: The limits required by the spec are enforced from the database, not through the existing limiter, because that limiter does nothing without `UNKEY_ROOT_KEY`.

- Anonymous uploads: per source (salted hash of the client IP) at most 20 unclaimed files and 150 MB in any 24 hours, counted from `PendingUpload` rows; plus an instance-wide ceiling on unclaimed bytes (default 2 GB) so header spoofing cannot fill storage. All three are environment-configurable.
- Reuse and verification attempts: counted in `AttachmentReuseChallenge` rows (see R9).
- `checkRateLimitAndThrowError` is still called first where configured, as a cheap outer layer.

**Rationale**: A MUST in the spec cannot depend on an optional third-party key. The global ceiling exists because `getIP` trusts client-supplied forwarding headers when the instance is not behind a proxy that overwrites them.

**Alternatives considered**: Redis counters (Redis is optional here too); requiring a CAPTCHA/bot check before upload (the repo's bot detection is itself flag-gated and optional).

## R6. Who may reach a file (FR-014 – FR-017, FR-020, FR-021, FR-049)

**Decision**: One service, `BookingAttachmentAccessService`, is the only code that decides access; every route and procedure calls it. It accepts exactly one credential and returns the set of attachments that credential may see and whether it may change them.

| Credential | Establishes | May see | May change |
|---|---|---|---|
| Signed-in user (not impersonated) | `BookingAccessService.doesUserIdHaveAccessToBooking` for the attachment's own booking | every file on that booking | remove any file (FR-023) |
| Seat link (`seatReferenceUid`) | the seat, and through it the booking | that seat's own files; resources if released | that seat's attendee-added files, before start, booking active |
| Booking link (`uid`) on a **non-seated** booking | the booking | attendee-added files; resources if released | attendee-added files, before start, booking active |
| Booking link (`uid`) on a **seated** booking | nothing | nothing | nothing |
| Signed webhook token (R13) | one booking | every file on that booking | nothing |

Rules applied on top:

- **Resources are released** to link/seat credentials only while the booking is `ACCEPTED` and, when the event requires payment, `paid` is true. Hosts always see them.
- **Cancelled or rejected booking, or cancelled seat**: link/seat credentials see and change nothing. (The spec states this for resources and for seats; it is silent on a non-seated attendee's own files after cancellation. Refusing is the conservative reading and is consistent with the seat rule.)
- **Impersonated sessions** (`session.user.impersonatedBy` set) never receive file content. They may list metadata and delete, which administrators can do anyway.
- **A booking is "seated"** for this purpose if its event type has `seatsPerTimeSlot`, or it has any `BookingSeat`, or the attachment carries a seat reference. The check does not rely on the event type's current setting alone, because that can be edited after files exist.
- **Uniform refusal**: every failure (unknown number, other booking, other seat, not released, feature off, deleted) returns the same "This file isn't available" result with status 404, so a caller cannot tell which applied.

**Rationale**: Reusing `BookingAccessService` gives FR-015 exactly ("already permitted to view that booking's details") and already excludes round-robin pool members who are not on the booking. Centralising the decision is what makes SC-008 testable as a matrix.

**Alternatives considered**: Authorizing in each route (the usual source of one forgotten check); a separate per-file secret for attendees (the spec makes the booking link the credential).

**Residual risk to confirm with the PRD owners**: an administrator who impersonates a host can read a booking's `uid` in that host's bookings list and then use the public booking page without a session, where the server cannot recognise them. Content is refused inside the impersonated session, the Files UI is hidden there, and the storage view shows no `uid`, but the booking link is by specification a bearer credential. Closing this fully would require attendee access to depend on something a host's UI never shows, which contradicts FR-016. Seat links are not shown in the host's list, so seated bookings are not affected.

## R7. Seats (FR-017, US6)

**Decision**: Attendee-added files on a seated booking store the seat's `referenceUid` as a plain string (`seatReferenceUid`), not a foreign key, plus `seatCancelledAt`. Cancelling a seat deletes the `BookingSeat` row in the existing flow; the files must survive that for 30 days and must not silently turn into booking-wide files, which a nullable foreign key with `SET NULL` would do. The seat-cancel flow sets `seatCancelledAt` and the retention date. The per-seat file limit counts rows with the same `seatReferenceUid`.

**Rationale**: The spec requires files to be associated with their seat (assumption 3) and to follow the cancelled-booking schedule (US6.4).

**Alternatives considered**: Foreign key to `BookingSeat` with cascade (deletes immediately, contradicting US6.4); keying by attendee email (two seats can be booked with the same email).

## R8. Serving files safely (FR-018, FR-019)

**Decision**: A single content route serves every file. The response is derived only from the stored, validated extension through a fixed table:

| Extension | `Content-Type` sent | Disposition |
|---|---|---|
| `pdf` | `application/pdf` | inline for Open, attachment for Download |
| `png`, `jpg`/`jpeg`, `gif`, `webp` | the matching image type | inline for Open, attachment for Download |
| everything else (incl. `svg`, `heic`, `txt`, `csv`, Office, `zip`) | `application/octet-stream` | always attachment |

Always sent: `X-Content-Type-Options: nosniff`, `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'` (plus `sandbox` for images and all downloads), `Cross-Origin-Resource-Policy: same-origin`, `Cache-Control: private, no-store`, `Referrer-Policy: no-referrer` (the URL can carry a booking link). The type declared by the uploader or a remote server is stored for information and for webhooks and never used to build a response.

File names are sanitised once, on arrival: path components dropped, control and bidirectional-override characters removed, Unicode normalised, trailing dots/spaces trimmed, length capped at 120 with the extension preserved, fallback `file.<ext>`. The accepted type is the **last** extension, lower-cased. `Content-Disposition` uses RFC 5987 encoding. Email templates escape the name; calendar descriptions additionally strip line breaks.

**Rationale**: Files are served from the application's own origin, so an attacker-supplied SVG or mislabelled HTML rendered inline would run with the viewer's session. Forcing download for everything that is not a PDF or raster image, with `nosniff`, removes that class; the sandbox policy is defence in depth.

**Alternatives considered**: Sanitising SVGs (violates byte-for-byte storage and is fragile); a separate cookieless download domain (best isolation, but self-hosters cannot be required to provision a second origin; can be added later behind the same route); trusting magic-byte sniffing (the spec defines type by extension, and sniffing does not make active content safe).

**To verify during implementation**: that the PDF policy above does not break built-in PDF viewers in Chromium, Firefox and Safari; if it does in any, PDFs fall back to download in that browser family rather than loosening the policy.

## R9. Proving control of an email address for reuse (FR-032 – FR-035)

**Decision**: A dedicated one-time challenge, not the shared TOTP code.

1. The attendee enters a file number and asks for a code. The server always answers the same way and sends a 6-digit code to the email typed on the booking form (or the booking's attendee email after booking). The code is random, stored hashed in `AttachmentReuseChallenge`, valid 10 minutes, single use, and locked after 5 wrong attempts.
2. The attendee submits number + code. The server verifies the challenge, then looks for an attachment with that number that is `READY`, of kind upload/link/reuse (never resource), whose recorded uploader email equals the verified email, on a booking that still exists. On success it creates a pending upload that references the same blob and is **bound to the verified email**, and returns an ordinary upload reference.
3. That reference is claimed like any upload, with one extra condition: the booking's (or seat's) attendee email must equal the bound email.

Every failure at step 2 or 3, including a wrong code, returns the same generic "couldn't use that file". Requests for codes and attempts are limited per email and per source from the challenge table (R5).

**Rationale**: The existing TOTP has no attempt counter of its own, and on an instance without the external limiter a 6-digit code can be brute-forced; combined with sequential file numbers that would let anyone copy another person's files, which is precisely what FR-033 exists to prevent. Routing reuse through the pending-upload mechanism means limits, seat scoping, transactions and audit are shared with uploads rather than reimplemented.

**Alternatives considered**: `verifyCodeUnAuthenticated` as is (weakness above); a magic link (adds a second tab to the booking flow); matching the typed email (rejected in the spec).

## R10. Fetching files from links (FR-025 – FR-031, FR-051)

**Decision**: A new fetcher, `fetchPublicFile`, in `packages/lib/server/`, used only by link import. It does **not** call `validateUrlForSSRF`, whose self-hosted mode permits internal addresses. Behaviour:

- `http:` and `https:` only; no credentials in the URL; default ports only unless the host is on the operator allowlist with an explicit port.
- Resolve the host once, reject unless **every** resolved address is public (`ipaddr.js` range `unicast`, with IPv4-mapped/NAT64/6to4 forms unwrapped), then **connect to the address that was checked** by supplying it through the socket `lookup` option, so a second DNS answer cannot redirect the connection. A resolution failure is a failure, not a pass.
- Hosts equal to the instance's own URLs are refused before resolution.
- Redirects are followed manually, at most 5, and each hop is validated the same way.
- Operator allowlist `BOOKING_ATTACHMENTS_LINK_ALLOWED_HOSTS` (exact host names, optional port) lifts only the private-range checks. Loopback, link-local (which contains the cloud metadata addresses), unspecified addresses and the known metadata host names are refused for allowlisted hosts too.
- No cookies, no authorization headers, no proxy environment variables; a fixed user agent.
- One 60-second deadline for the whole chain; bytes are counted while streaming and the transfer is aborted at the size limit; only status 200 is accepted; compressed transfer encodings count against the limit after decoding.
- Provider rewriting (Google Drive, Dropbox, OneDrive, Box share links → direct download form) is a pure function applied before the first request; the rewritten URL goes through the same validation.

The file name comes from `Content-Disposition`, else the last path segment, then through the sanitiser in R8. The result must have an accepted extension, be non-empty and within the limit, and must not be served as `text/html`; otherwise nothing is stored.

Failures map to a fixed enum: `NEEDS_PERMISSION` (401/403, or an HTML page from one of the four providers), `NOT_FOUND` (404/410), `TOO_LARGE`, `NOT_ACCEPTED_TYPE`, `TIMED_OUT`, `LINK_NOT_ALLOWED` (any address or scheme refusal), `UNAVAILABLE` (everything else). Only the enum is stored and shown. Each import logs host, outcome and duration; never the URL, headers or body.

The submitted URL is kept on the row only while the entry is pending or failed, so retry works, and is cleared on success. It is never returned by any API, email or webhook.

**Rationale**: Anonymous attendees choose the URL and get the result back, so this is a classic server-side request forgery surface; the three weaknesses of the existing helper (private ranges allowed on self-hosted, check separated from use, fail-open DNS) each defeat FR-027 on their own.

**Alternatives considered**: Extending `validateUrlForSSRF` with a strict flag (would still leave the time-of-check/time-of-use gap; and changing shared behaviour risks webhooks); fetching through an egress proxy (the right answer for large operators, cannot be required of self-hosters; the fetcher does not preclude it).

## R11. When imports run and what emails wait for (FR-030, FR-042)

**Decision**: Link entries are inserted as `FETCHING` rows in the booking transaction (they count towards the limit immediately). After the transaction commits the import starts in-process, and a Tasker task (`importBookingAttachmentLink`) is also scheduled as the durable path: it is idempotent (it claims the row with a conditional update) and handles retries and process restarts. A row still `FETCHING` when the task's last attempt ends is marked `TIMED_OUT` by that attempt; the daily job fails any row left `FETCHING` for more than an hour as a backstop.

Booking emails wait for pending imports before rendering, for at most `BOOKING_ATTACHMENTS_EMAIL_WAIT_MS`. The default is 8 seconds on the synchronous email path, because that path runs inside the booking request and the spec also requires the booking to return immediately; where emails are already sent through the Tasker (`booking-email-sms-tasker` flag) the wait is up to 90 seconds. Either way emails are sent regardless afterwards and list whatever is ready.

**Rationale**: FR-042 is a SHOULD and conflicts with US5.1 ("created immediately") when emails are sent in-request. Splitting by email path honours both where the infrastructure allows it.

**Alternatives considered**: Always blocking 90 seconds (unacceptable booking latency); never waiting (most emails would omit linked files).

## R12. Reschedule, cancellation and retention (FR-043, FR-046, edge cases)

**Decision**:

- **Reschedule**: because a reschedule creates a new booking row, attachment rows are **moved** to the new booking (their `bookingId` is updated; numbers unchanged) inside the same transaction that creates it. For a seat reschedule only that seat's rows move. Resources already copied move too; no second copy is made.
- **Retention date**: each row stores `deleteAfter`. It is set at creation (booking end + 90 days), on reschedule (new end + 90 days), on cancel/reject and on seat cancel (now + 30 days). The daily job also **reconciles** it from the booking's current state before deleting (cancelled/rejected → at most now + 30 days; unpaid payment-required booking whose start has passed → start + 30 days; otherwise end + 90 days), so a code path that changes a booking without calling the hook cannot leave files past their date.
- **Daily job** (`/api/cron/booking-attachments-cleanup`, same key check as the other cron routes): reconcile, delete due attachments, delete expired pending uploads and challenges, delete orphan blobs. It runs with the feature switched off as well.
- **Deletion with the booking, user or event type**: rows cascade; blobs go in the orphan sweep within 24 hours.

**Rationale**: The booking table has no cancellation timestamp, so the date must be stored when the event happens; reconciliation covers the many places bookings change state.

**Alternatives considered**: Computing everything at sweep time (no way to know when a booking was cancelled); leaving files on the old booking and pointing at them (breaks every access check that keys on the booking).

## R13. Emails, calendar entries and webhooks (FR-041, FR-044, FR-045)

**Decision**:

- **Emails**: a `files` list is added to the per-recipient data. Attendee emails list what that attendee's link may see, with Open links that carry the same booking or seat link the email already contains. Host emails list everything, with Open links that carry no credential and require the host to be signed in.
- **Calendar event description**: numbers and names only. On seated events the shared calendar event lists **resources only**, because one calendar event is visible to every seat; each seat's own files appear in that seat's email and its attached invitation.
- **Stored responses**: the Attachments question's submitted value (upload references and raw links) is consumed by the attachment step and **removed** from the booking's stored `responses`, so references and token-bearing links cannot reach emails, calendar descriptions, webhook `responses` or exports through existing code that prints responses.
- **Webhooks**: a new trigger `BOOKING_ATTACHMENTS_CHANGED`, and an additive `attachments` array on booking-created and booking-rescheduled payloads; no existing field changes. Each entry has number, name, size, declared content type and a retrieval URL carrying an HMAC-SHA256 token over (booking id, attachment id, expiry) with a key derived from `CALENDSO_ENCRYPTION_KEY` for this purpose only. Tokens expire after 7 days; a later attachments-changed delivery carries fresh ones. A token cannot be built from a booking `uid` or a seat link.

**Rationale**: Each channel shows exactly what its reader could already open. Removing the raw field value closes the most likely accidental leak, since several existing templates print all responses.

**Alternatives considered**: Putting the booking `uid` in webhook URLs (on seated bookings every seat knows the `uid`, forbidden by FR-044); non-expiring tokens (a leaked delivery log would grant access for the whole retention period).

## R14. Feature switch, configuration, administration, audit, metrics

**Decision**:

- **Switch**: `booking-attachments` added to `AppFlags` and seeded disabled by migration; the GA release adds a migration enabling it. Checked server-side in every entry point; when off, routes return the uniform refusal and UI is not rendered.
- **Configuration** (environment, added to `.env.example` and `turbo.json`): storage backend and S3 settings, per-file limit in MB (default 25), link allowlist, anonymous upload quotas, email wait. See [contracts/configuration.md](./contracts/configuration.md).
- **Administrator storage view**: admin-only procedures returning totals and metadata, and a delete. No procedure in the admin router returns content or a booking `uid`. Deletion writes a "File removed" audit entry with the administrator as actor.
- **Activity history**: four new `BookingAuditAction` values with action services following the existing per-action pattern.
- **Adoption measures**: an admin-only query computed from the tables (event types with the question or resources, bookings with files, resource opens via a counter on resource copies, import outcomes and durations by host from columns on link rows) plus the structured import log.

**Needs sign-off**: schema changes (new tables, two enum additions, feature seed).

## R15. Scope and delivery shape

**Decision**: The Attachments question is added to booking-form field types only; it is excluded from Routing Forms' field list, API v2 and platform atoms, as the spec states. Hosts' resources are managed from a new event-type tab in the web app.

The repository limits pull requests to about 500 changed lines and 10 files, so the feature is delivered as a sequence of small, flag-dark slices rather than one branch; the order is in [plan.md](./plan.md).

**Rationale**: Each slice is reviewable and revertible; nothing is user-visible until the flag is enabled.

---

**All Technical Context unknowns are resolved; no NEEDS CLARIFICATION remains.**
