# Research: Booking Attachments

**Feature**: `001-booking-attachments` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

Each section resolves an unknown or integration question from the plan's Technical Context. No question could be put to stakeholders during planning, so every choice below was decided here and the reasoning is recorded so reviewers can challenge it.

---

## R1. Where file bytes live (FR-005, FR-051)

**Decision**: Add a storage port, `AttachmentStorage`, with two drivers:

- `DatabaseAttachmentStorage` (the default) stores the bytes in a `bytea` column of a new `StoredFile` table.
- `S3AttachmentStorage` is selected with `BOOKING_ATTACHMENTS_STORAGE=s3` and the matching S3 environment variables.

Metadata rows (`BookingAttachment`, `EventTypeResource`) only point to a `StoredFile`. Repositories never `select` the `data` column except in the single "read content" method.

**Rationale**:
- The repo has no object-storage client today. Avatars are stored as base64 strings in Postgres (`Avatar.data`, `packages/lib/server/avatar.ts`).
- Self-hosted Cal.diy instances must work without extra infrastructure, so the database is the safe default.
- `bytea` keeps the bytes exact. Base64-in-`String` (the avatar pattern) inflates storage by 33% and invites accidental transformation. The avatar path also converts SVG to PNG, which would break FR-005.
- Keeping the content in its own table lets us delete metadata and content separately. A periodic orphan sweep then cleans content left behind when bookings are cascade-deleted. This works for both drivers, because Prisma cascades cannot delete S3 objects.

**Alternatives considered**:
- Base64 in a `String` column like `Avatar`: rejected for size inflation and the risk of re-encoding.
- Local filesystem: breaks on multi-instance and serverless deployments.
- S3 only: forces infrastructure on every self-hoster.

**Dependency note (CLAUDE.md "Ask first")**: the S3 driver needs `@aws-sdk/client-s3`, a new dependency. It is isolated in its own PR (PR 9 in the plan) and must get maintainer sign-off before merge. The DB driver and everything else ship without new dependencies. If the dependency is refused, the S3 driver can be dropped without affecting any other PR.

## R2. Upload transport and size limits (FR-004, FR-007, SC-004)

**Decision**: Uploads go to new **App Router route handlers** under `apps/web/app/api/booking-attachments/`. Each request carries the raw file bytes as the body (not multipart):

- `Content-Type` is the browser-reported type.
- `X-File-Name` is the URI-encoded name.

The handler streams `request.body`, counts bytes and aborts with 413 as soon as the configured maximum is exceeded. It never buffers more than the maximum. The client uses `XMLHttpRequest` so it can show `upload.onprogress`.

**Rationale**:
- Booking creation (`apps/web/pages/api/book/event.ts`) and tRPC run on the Pages Router with Next's default 1 MB body limit. Raising that limit globally would widen the attack surface for every endpoint.
- App Router route handlers have no implicit body limit.
- `apps/web/proxy.ts` only matches a few auth and embed paths. Requests to `/api/booking-attachments/*` therefore don't go through the proxy and aren't subject to its client body-size cap. **Constraint**: this matcher must not be extended to cover these paths.
- Raw bodies avoid multipart parsing. `formidable` and `multer` are only version pins in this repo, not dependencies, so multipart would need a new dependency.

**Alternatives considered**:
- tRPC with base64 payloads (the avatar pattern): 1 MB limit and 33% inflation.
- Multipart through `request.formData()` (`apps/web/app/api/parseRequestData.ts`): it buffers the whole body before we can enforce the limit.
- Presigned direct-to-S3 uploads: unavailable for the DB driver.

## R3. Booking-page session for upload claims (FR-008, edge case "someone else's upload reference")

**Decision**: When the booker form mounts, the booker generates a random 256-bit **upload session token** (`crypto.getRandomValues`, base64url). It is kept in memory in the booker store only and sent as the `X-Booking-Upload-Session` header on every upload.

- The server stores only `sha256(token)` (`uploadSessionHash`).
- At booking creation the client sends the token as a top-level request property, `attachmentUploadSession`. It is not part of `responses`, so it is never persisted in `Booking.responses`.
- A claim succeeds only when every referenced upload has `bookingId IS NULL`, `claimedAt IS NULL`, a matching `uploadSessionHash`, the same `eventTypeId` and the same `fieldName`.
- The claim is one conditional `updateMany` inside the booking transaction. If the updated row count differs from the number of references, the transaction rolls back (FR-011).

**Rationale**: Cookies are unreliable inside third-party embed iframes, and Cal.diy embeds are a major channel. A header token works the same in embeds, the booker page and platform pages. The upload reference is a UUID and the session token is a separate secret. Copying someone's reference is not enough to claim their file, and each reference can be claimed only once.

**Alternatives considered**:
- An httpOnly cookie: blocked in embeds by third-party cookie policies.
- A signed reference with no session: a copied reference would then be enough to claim the upload.

## R4. Abuse controls for anonymous uploads (FR-010)

**Decision**: Two independent layers:

1. **Rate limit**: `checkRateLimitAndThrowError({ rateLimitingType: "core", identifier: "bookingAttachmentUpload:" + piiHasher.hash(getIP(req)) })`, the same pattern as `apps/web/pages/api/book/event.ts`.
2. **Database caps**, which work even when Unkey is not configured (`packages/lib/rateLimit.ts` allows every request without `UNKEY_ROOT_KEY`, which is typical when self-hosting):
   - Per client (`uploadClientHash` = hashed IP): at most 125 MB and 25 unclaimed uploads. The byte cap is configurable with `BOOKING_ATTACHMENTS_MAX_PENDING_BYTES_PER_CLIENT`.
   - Instance-wide: at most 2 GB of unclaimed bytes as a backstop (`BOOKING_ATTACHMENTS_MAX_PENDING_BYTES_TOTAL`).
   - The caps are checked before streaming, and the byte total is checked again after the size is known.
3. Upload requests also have to name an event type that is public, has the feature flag on and has an `attachments` field. The `fieldName` must belong to that event type.

**Rationale**: The spec requires protection against unauthenticated storage exhaustion. The existing rate limiter can't provide that on its own when it is disabled.

**Alternatives considered**:
- Requiring Turnstile on every upload: Turnstile is optional in this repo, and an upload is not a submission.
- Only checking at booking time: by then the storage has already been consumed.

## R5. Link import fetcher and network policy (FR-015 – FR-020, FR-052)

**Decision**: Add a dedicated fetcher, `packages/features/booking-attachments/lib/linkImport/safeFetch.ts`, built on `node:http`/`node:https`. It needs no new dependency.

- **Allowed requests**: protocol must be `http:` or `https:`, the method is GET, and no credentials or cookies are sent.
- **Connection-time address check**: a custom `lookup` function resolves the host with `dns.lookup({ all: true })`. It rejects the connection if any resolved address fails `isPrivateIP()` from `packages/lib/ssrfProtection.ts`, or matches a cloud-metadata or loopback hostname. Literal IP hosts go through the same check. Because the socket connects only to the address that was validated, DNS rebinding can't bypass it.
- **Redirects**: followed manually, at most 5 hops. Every hop repeats the protocol and address checks.
- **Allowlist**: hosts in `BOOKING_ATTACHMENTS_LINK_HOST_ALLOWLIST` (comma-separated, exact hostname match) skip the private-address check. They still can't reach cloud-metadata endpoints.
- **Limits**: a 60 s total deadline (`AbortController`). The body is streamed with a byte counter that aborts when the configured maximum is exceeded. The result's extension and content type are then checked against the accepted list.
- **Failure handling**: failures map to a fixed `AttachmentFailureReason` enum (permission denied 401/403, not found 404/410, too large, timed out, unsupported type, blocked address, server error 5xx and other cases), plus the numeric status. Response bodies of failed requests are discarded unread. A 200 with `text/html` is "unsupported type".
- **Logging**: each import is logged with `{ host, outcome, statusCode, durationMs, bytes }`. URLs are logged without query strings, and content is never logged.

**Rationale**: `validateUrlForSSRF` in `packages/lib/ssrfProtection.ts` isn't enough, for three reasons:
- it allows private IPs and plain HTTP when `IS_SELF_HOSTED`;
- it checks DNS before connecting (time-of-check to time-of-use gap);
- it treats DNS failure as allowed.

Link imports are triggered by anonymous attendees and their result is readable back as a file, so they need the stricter rule the spec requires. We reuse `isPrivateIP` (built on `ipaddr.js`, already a dependency of `packages/lib`) instead of duplicating IP range logic.

**Alternatives considered**:
- Global `fetch` (undici) with `redirect: "manual"`: it can't pin the connect-time address without an undici `Agent` with a custom `connect.lookup`, and `undici` isn't a declared dependency.
- Extending `validateUrlForSSRF` with a strict mode: the time-of-check gap remains.

## R6. Share-link rewriting (FR-016)

**Decision**: A pure function, `toDirectDownloadUrl(url)`, applies these rewrites:

| Input | Output |
|---|---|
| `drive.google.com/file/d/<id>/view…` and `/open?id=<id>` | `https://drive.google.com/uc?export=download&id=<id>` |
| `dropbox.com/...?...dl=0` (or no `dl`) | same URL with `dl=1` |
| `1drv.ms/...`, `onedrive.live.com/...` | follow as given; for `onedrive.live.com/?…` replace `redir` → `download` when present |
| `app.box.com/s/<shared>` | `https://app.box.com/shared/static/<shared>` |
| anything else | unchanged |

Rewriting happens before the first network check, so rewritten URLs still go through R5.

**Rationale**: This covers the URL shapes the spec names. It is unit-testable with a table of cases.

**Alternatives considered**: provider APIs with OAuth. These are out of scope and would need credentials.

## R7. Running link imports and deferring emails (FR-015, FR-022)

**Decision**: Use the existing **legacy DB tasker** (`packages/features/tasker/tasker.ts`, processed every minute by `/api/tasks/cron`) and add two task types:

- **`bookingAttachmentsImport`** `{ bookingId }`: created right after the booking commits, whenever link entries exist. It imports every `IMPORTING` attachment on the booking (up to 5 per question, in sequence) and updates each row to `READY` or `FAILED`. For each finished import it fires the attachments-changed webhook. When none are left importing, it moves the deferred-email task's `scheduledAt` to now.
- **`bookingAttachmentsDeferredEmails`** `{ bookingId, action, ...BookingEmailAndSmsTaskPayload }`: scheduled at `createdAt + 90 s` with `referenceUid = "booking-attachments-emails:<bookingUid>"`. It sends the same emails the booking flow would have sent inline. It does this by delegating to the existing `BookingEmailAndSmsTaskService` (`packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`), which already rebuilds the `CalendarEvent` from a `bookingId` and dispatches confirm, request or reschedule emails.

Only bookings that contain link entries take this path. Bookings with only uploads, or with no attachments, send emails inline exactly as today (SC-004).

Retrying a failed link reuses the import task, but never re-sends emails.

**Rationale**:
- The DB tasker is durable and retries. It works self-hosted without trigger.dev and already supports `scheduledAt` and `referenceUid`.
- The trigger.dev `Tasker` subclasses fall back to *synchronous* execution when async isn't configured. That would block the booking response for up to 60 s, which violates SC-004.
- Moving the deferred task's `scheduledAt` forward means exactly one task sends the emails, so there's no race between the "imports done" path and the "90 s elapsed" path.

**Known trade-off**: the tasks cron has one-minute granularity. An import may therefore start up to ~60 s after booking, and emails go out between 90 s and ~150 s after booking in the worst case. The spec's "within 90 s" is met when imports finish early and the cron is timely. The plan records this under Complexity Tracking, and a follow-up can move both tasks to trigger.dev when `ENABLE_ASYNC_TASKER` is set.

**Alternatives considered**:
- Inline import in the booking request: blocks Confirm.
- Fire-and-forget promises: lost on serverless.
- A trigger.dev-only implementation: unavailable on most self-hosted instances.

## R8. Credentials and authorization (FR-024, FR-025, FR-036, FR-048)

**Decision**: Use a single authorization service, `BookingAttachmentAccessService`, that resolves a **viewer** from the request. There are three viewer kinds:

- **Host viewer**: a signed-in user who is either
  - the booking's organizer (`booking.userId`), or
  - a user whose email is among the booking's attendees and who is a host of the booking's event type. This is the existing co-host representation for collective bookings.

  Team admins and round-robin hosts who weren't assigned the booking get no access.

  **We deliberately do not reuse `BookingAccessService.doesUserIdHaveAccessToBooking`.** It grants access to team and org admins, and its `PermissionCheckService` is currently a stub that returns `true`. FR-036 forbids both.
- **Booking-credential viewer**: `?credential=<booking.uid>`.
  - On non-seated bookings it is the whole attendee party (spec Assumptions).
  - On seated bookings the booking uid is the host-level link that seat attendees never receive. It grants **read** access to all files, because webhook URLs use it, but no attendee-side management.
- **Seat-credential viewer**: `?credential=<BookingSeat.referenceUid>`. It can see and manage only attachments whose `bookingSeatId` is its seat, plus released resources.

**Instance admins get no implicit viewer.** Admin routes only return metadata DTOs (no names, no content) and offer delete.

**File URL shape**:
- `/api/booking-attachments/files/<attachmentId>?credential=<cred>` for attendees and webhooks.
- `/api/booking-attachments/files/<attachmentId>` for hosts, authorized by session.

`attachmentId` is a UUID. File numbers (`F-n`) never appear in a URL.

**Rationale**: This reuses the existing link-holder model (booking uid and seat `referenceUid` already authorize booking-page access) and meets the narrowed host scope required by the spec.

**Alternatives considered**:
- Separate HMAC-signed file tokens: these would add key management. The spec defines the credential as the booking link.
- Using `BookingAccessService`: too broad, as described above.

## R9. Safe delivery headers (FR-026, FR-027, FR-031)

**Decision**: Every file response sets:

- `X-Content-Type-Options: nosniff`
- `Cache-Control: private, no-store`
- `Referrer-Policy: no-referrer`, because the credential is in the URL
- `Cross-Origin-Resource-Policy: same-origin`
- `Content-Disposition` with an ASCII fallback `filename="…"` plus an RFC 5987 `filename*=UTF-8''…` built from the cleaned name

A file is served **inline** only if all of these hold:
1. The stored content type is one of `application/pdf`, `image/png`, `image/jpeg`, `image/gif`, `image/webp` or `text/plain`.
2. The extension maps to that same type.
3. The first bytes match that type's signature (`%PDF-`, PNG signature, `FFD8FF`, `GIF8`, `RIFF....WEBP`). Text files must contain no NUL bytes in the first 8 KB.

Inline text is sent as `text/plain; charset=utf-8`. Every other file is sent as `attachment` with `Content-Type: application/octet-stream` (the original type is preserved in metadata and in webhook payloads).

CSP:
- Inline images and text: `Content-Security-Policy: default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; sandbox`.
- PDFs: `default-src 'none'; object-src 'self'; style-src 'unsafe-inline'`, without `sandbox`, because Chromium's built-in PDF viewer refuses to render in a sandboxed document. Built-in browser PDF viewers don't run PDF JavaScript in the app origin. The quickstart includes a manual check that a PDF opens inline in Chromium, Firefox and Safari.

**Name cleaning** (`sanitizeAttachmentFileName`):
- Normalize to Unicode NFC.
- Strip path components (both `/` and `\`) and control characters (C0, C1, DEL, and bidi overrides U+202A–U+202E and U+2066–U+2069).
- Replace `"`, `;` and line breaks.
- Collapse whitespace.
- Truncate to 120 characters while keeping the extension.
- Fall back to `file.<ext>`.

The raw name is never used in a header.

**Rationale**: Files are served from the app origin, and no separate user-content domain exists to isolate them. These rules match the spec's Assumptions. Checking magic bytes prevents a file labelled PDF/PNG that contains HTML from being rendered.

**Alternatives considered**:
- A separate sandbox domain: deployment-dependent, so it can't be the default for self-hosters. Operators can add it later.

## R10. File numbers (FR-023)

**Decision**: `BookingAttachment.number Int @unique @default(autoincrement())`. Prisma on PostgreSQL backs this with a sequence, so numbers are unique instance-wide, monotonic and short. They are displayed as `F-<number>` by `formatAttachmentNumber()`.

- **Replace** updates the same row with a new `storedFileId`, so the number is kept.
- **Retry** updates the same row.
- **Reuse** creates a new row, so it gets a new number.
- Unclaimed uploads also consume numbers. Gaps are acceptable.

**Rationale**: This needs no new infrastructure, and the spec states numbers are display-only (R8 enforces that).

**Alternatives considered**:
- Random short codes: these would hide guessability, but the spec already treats numbers as non-secret.
- Per-booking counters: these need locking and aren't unique instance-wide.

## R11. Concurrency at the limit (edge case "concurrent adds near the limit")

**Decision**: Attendee add, reuse and retry operations run in an interactive Prisma transaction. The transaction first takes a row lock with `SELECT id FROM "Booking" WHERE id = $1 FOR UPDATE`, or on the `BookingSeat` row for seats. It then counts the party's or seat's attachments for that field and inserts only if the count is under the limit. The lock is a repository method, `lockBookingForAttachmentChange(tx, …)`.

**Rationale**: This is the simplest correct choice, because contention per booking is tiny.

**Alternatives considered**:
- Serializable isolation with retry: more code paths for the same result.
- A unique slot index: awkward with variable limits.

## R12. Booking form field type (FR-001, FR-014)

**Decision**: Add a new field type, `"attachments"`, to:

- `fieldTypeEnum` in `packages/prisma/zod-utils.ts`;
- `fieldTypesConfigMap` in `packages/features/form-builder/fieldTypes.ts` (label `attachments`, not system-only, no options, no pricing);
- a new `propsType: "attachments"` in `packages/features/form-builder/propsTypes.ts` and `schema.ts`;
- a new component in `apps/web/modules/form-builder/components/Components.tsx`, rendered through a new branch in `FormBuilderField.tsx`.

Per-field settings are added to `baseFieldSchema` as `attachmentsConfig: { maxFiles: 1–5 (default 3), allowLinks: boolean (default true) }`.

**Submitted value**: `{ uploads: string[] /* upload refs */, links: string[] /* urls */ }`.
- Validation is in `fieldTypesSchemaMap.attachments`: required means at least one entry, the total must be at most `maxFiles`, links must parse as http(s) URLs and are rejected when `allowLinks` is false, and each item length is bounded.

**Persisted value**: after the claim, the `responses[fieldName]` value is rewritten to an array of file numbers, `["F-1042", "F-1043"]`. That fits the existing `dbReadResponseSchema` (`string[]`), so no read-schema change is needed. It also means no upload references or URLs end up in `responses`.

**When the flag is off**, `attachments` fields are removed from booking fields where the public event is loaded, so they're hidden from the booker and never required.

**API v1/v2**: these are out of scope. API v2's internal-to-API transformer already maps unknown field types to `type: "unknown"`, so its output is unaffected. Bookings created through the API ignore `attachments` fields, which are treated as optional.

**Rationale**: This follows the existing four-map pattern (`zod-utils`, `fieldTypes`, `propsTypes`, `Components`) that the research agent confirmed, plus the pluggable `fieldTypesSchemaMap` preprocess and superRefine hooks.

## R13. Booking creation integration (FR-011, FR-012, seats, recurring, reschedule)

**Decision**:

- **Regular bookings**: `saveBooking` in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` already runs inside `prisma.$transaction`. Pass an optional `attachmentClaim` input. Inside the same `tx`, `BookingAttachmentRepository.claimUploads(tx, …)` and `createLinkEntries(tx, …)` attach the uploads and create the link entries. `copyEventTypeResources(tx, …)` copies the resources: it creates new `StoredFile` rows that duplicate content, so resource rows stay independent (FR-045).
- **Seats**: `createNewSeat.ts` gets the same treatment inside its transaction. Its rows also set `bookingSeatId`. Resources are copied only once per booking, the first time an attachment-enabled seat booking is created, and are skipped if they already exist.
- **Reschedule (non-seat)**: in the same `saveBooking` transaction that cancels the original, `moveToBooking(tx, fromBookingId, toBookingId)` re-points the attachments so the numbers are kept. Seat reschedule (`handleSeats/reschedule/`) moves the seat's attachments with the seat.
- **Recurring**: claims happen only on the occurrence where `isFirstRecurringSlot` is true.
- **Resource visibility** is not stored. It is computed: attendees see resources only when `booking.status === ACCEPTED` and (no payment is required or `paid === true`). This covers FR-013 without hooking into `handlePaymentSuccess` or `confirm.handler` for state. Those flows already send emails, and the emails will include the resources once released.

**Rationale**: Claiming inside the existing transactions meets "both or neither" (FR-011) with minimal changes to the flow.

## R14. Emails, calendar description and webhooks (FR-041 – FR-043)

**Decision**:

- **CalendarEvent**: add an optional `attachments?: CalendarEventAttachment[]` to `CalendarEvent` (`packages/types/Calendar.d.ts`). Each entry holds `{ id, number, fileName, size, contentType, status, source, bookingSeatId | null, isResource }`. It carries no credential.
  - Fill it in `RegularBookingService` after the claim, and in the rebuild path used by `BookingEmailAndSmsTaskService`, `handleConfirmation` and `handlePaymentSuccess` via a shared `getCalendarEventAttachments(bookingId)`.
- **Per-recipient view**: `getAttachmentsForRecipient(evt, recipient)` in `packages/emails/lib/` filters the list and builds the URLs:
  - organizer and team members: session URL (no credential);
  - attendee of a non-seated booking: `?credential=<uid>`;
  - seat attendee: own seat files plus released resources with `?credential=<seatReferenceUid>`.
  - Unreleased resources are omitted for attendees.
- **Rendering**: an `<AttachmentsInfo>` row in `packages/emails/src/templates/BaseScheduledEmail.tsx`. The rescheduled, accepted and payment-confirmed emails extend this template.
- **Calendar text**: `getAttachmentsText(evt)` in `packages/lib/CalEventParser.ts` is added to `getRichDescription` and `getRichDescriptionHTML`.
  - Non-seated bookings list `F-n name` for each entry.
  - Seated bookings list resources and add "+N attendee files" (FR-040).
  - No links in either case.
- **Webhooks**:
  - BOOKING_CREATED and BOOKING_RESCHEDULED payloads get an `attachments` array through `EventPayloadType`. That type spreads `CalendarEvent`, so the raw `attachments` must be **mapped** to the public shape `{ number, name, size, contentType, status, url }` with booking-uid credential URLs before sending. The internal fields `bookingSeatId`, `id` and `source` are dropped.
  - The new `BOOKING_ATTACHMENTS_CHANGED` trigger is described in R15.

## R15. New webhook trigger (FR-043)

**Decision**: Add `BOOKING_ATTACHMENTS_CHANGED` to the `WebhookTriggerEvents` enum, with a migration (`ALTER TYPE "WebhookTriggerEvents" ADD VALUE`). Register it in:

- `packages/features/webhooks/lib/constants.ts` (`WEBHOOK_TRIGGER_EVENTS_GROUPED_BY_APP.core`);
- `apps/web/modules/webhooks/components/WebhookForm.tsx` (V2 list);
- `PayloadBuilderFactory` as a "booking"-type trigger;
- translations.

It is dispatched through the existing inline path, `handleWebhookTrigger` → `sendPayload`. That path signs payloads with `X-Cal-Signature-256` as today. The payload is the standard booking payload plus `attachmentChange: { action, fileNumber }`.

The trigger fires on add, replace, remove, reuse, import finished, import failed, host remove and admin delete. API v2's webhook input enum is out of scope, so subscribing via API v2 isn't supported in this release.

## R16. Audit history (FR-049)

**Decision**: Add `BookingAuditAction` values `ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED` and `ATTACHMENT_REUSED`, and one action service, `AttachmentAuditActionService`, registered in `BookingAuditActionServiceRegistry`. Its versioned data schema is `{ fileNumber, source, byAdmin? }`.

Actors:
- attendee → `makeAttendeeActor(attendeeId)`;
- host → `makeUserActor(user.uuid)`;
- admin → `makeUserActor(admin.uuid)` with `context.asInstanceAdmin = true`.

Entries are queued through `BookingAuditTaskerProducerService`.

**Gating change**: `BookingAuditTaskConsumer.shouldProcessAudit` drops every non-organization booking today. Cal.diy instances are mostly non-org, so FR-049 would then never record anything. Attachment actions are therefore processed whenever the global `booking-attachments` flag is on, regardless of organization or the team-level `booking-audit` flag. All other actions keep their current gating.

Audit data contains file numbers only, never file names. Admin deletes must not reveal names (FR-048), and keeping the rule uniform keeps it simple.

**Rationale**: This reuses the existing audit history model (spec: "the booking's existing audit history") with the smallest change needed to make it effective on Cal.diy.

## R17. Retention (FR-009, FR-044, FR-045)

**Decision**: Add a daily cron route, `apps/web/app/api/cron/booking-attachments-retention/route.ts`, modelled on `calendar-subscriptions-cleanup/route.ts` (`CRON_API_KEY` / `Bearer CRON_SECRET` auth). Register it in `apps/web/vercel.json` and in a new `.github/workflows/cron-bookingAttachmentsRetention.yml`. Each run processes in batches of 500:

1. Delete unclaimed uploads with `createdAt < now − 24 h`.
2. Delete booking attachments whose booking has
   - `endTime < now − 90 d`, or
   - `status IN (CANCELLED, REJECTED)` and `updatedAt < now − 30 d`.

   `Booking.updatedAt` stands in for the cancellation time. Any later update can only extend retention, and the 90-day-after-end rule still caps it.
3. Delete `StoredFile` rows not referenced by any `BookingAttachment` or `EventTypeResource` and older than 1 h, and delete their S3 objects. This sweeps content left behind by cascades.

Deletion order is metadata first, then content. A crash can leave orphan content, which the next run removes, but never a dangling reference.

Retention keeps running when the feature flag is off (FR-050).

**Alternatives considered**:
- A `retainUntil` column maintained by every cancel and reject path: it would touch many flows (seat cancel, API cancel, reject, request-reschedule) for marginal precision.

## R18. Admin storage view (FR-046 – FR-048)

**Decision**: Add tRPC procedures under the existing admin router (`packages/trpc/server/routers/viewer/admin/_router.ts`, `authedAdminProcedure`):

- `attachmentStorage.getForUser({ userId, cursor })`: returns `{ totalBytes, items: [{ id, number, size, fileType, status, uploadedAt, bookingStartTime }] }` for attachments on bookings where `userId` is the organizer. `fileType` is a coarse category derived from content type (e.g. "PDF", "Image", "Spreadsheet").
- `attachmentStorage.getInstanceTotal()`.
- `attachmentStorage.deleteFile({ attachmentId })`.

The DTO deliberately has no `fileName` and no URL. The UI is a "Storage" section added to `apps/web/modules/users/views/users-edit-view.tsx`.

## R19. Feature flag (FR-050)

**Decision**: Add `"booking-attachments"` to `AppFlags` in `packages/features/flags/config.ts`, plus a seed migration that inserts it as `OPERATIONAL` with `enabled=false` (per `agents/rules/data-prisma-feature-flags.md`). Check it with `FeaturesRepository.checkIfFeatureIsEnabledGlobally("booking-attachments")`.

When the flag is off:
- upload, add, link, reuse and retry endpoints return 403;
- the question type is hidden from the booker and from the form builder's type picker;
- the Resources tab is hidden;
- reading and downloading files, host and admin remove, and retention all keep working.

## R20. Configuration (FR-051)

**Decision**: Read these environment variables in `packages/features/booking-attachments/lib/config.ts`, validated with zod at first use, and document them in `.env.example`:

| Variable | Default | Purpose |
|---|---|---|
| `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB` | `25` | per-file cap (uploads + imports) |
| `BOOKING_ATTACHMENTS_STORAGE` | `database` | `database` \| `s3` |
| `BOOKING_ATTACHMENTS_S3_BUCKET`, `_S3_REGION`, `_S3_ENDPOINT`, `_S3_ACCESS_KEY_ID`, `_S3_SECRET_ACCESS_KEY`, `_S3_FORCE_PATH_STYLE` | — | S3-compatible driver |
| `BOOKING_ATTACHMENTS_LINK_HOST_ALLOWLIST` | empty | comma-separated internal hosts allowed for link imports |
| `BOOKING_ATTACHMENTS_MAX_PENDING_BYTES_PER_CLIENT` | `131072000` (125 MB) | unclaimed-upload cap per client |
| `BOOKING_ATTACHMENTS_MAX_PENDING_BYTES_TOTAL` | `2147483648` (2 GB) | instance-wide unclaimed cap |

The maximum file size is also exposed to the booker (as a public prop computed server-side), so oversize files are rejected before upload (US1 scenario 5).

## R21. Recurring series visibility (edge case)

**Decision**: Initial uploads attach to the first occurrence.

- **Host views**: the details sheet for any occurrence lists that occurrence's files and the first occurrence's files, labelled "Series".
- **Attendee Files card**: an occurrence shows its own files plus the series files as read-only. The exception is the first occurrence's own link, where the series files are that occurrence's own files and can be managed.
- **Changes** after booking apply to the occurrence whose link is used.

**Rationale**: This matches the spec's edge case ("listed for the series in the host view; changes apply to the occurrence whose link is used") without duplicating content across occurrences.

## R22. Multiple Attachments questions

**Decision**: An event type may have more than one `attachments` field. Limits apply per field, per party or seat. Each attachment stores `fieldName`, and the Files card "Add" control asks which question when there is more than one. If a question is removed after bookings exist, its attachments remain (edge case) but no new adds are possible for it.

Resources (`source = RESOURCE`) have `fieldName = null` and don't count toward any limit.
