# Phase 0 Research: Booking Attachments

No `NEEDS CLARIFICATION` markers remained in the spec. This document records the technical decisions and the
repository facts they rest on. Items marked **Decided (no one to ask)** are judgement calls a reviewer may reverse.

## R1. Where the code lives
- **Decision**: New slice `packages/features/booking-attachments/`; web/tRPC glue in `apps/web/modules/booking-attachments` and `packages/trpc/server/routers/viewer/bookingAttachments`.
- **Rationale**: `architecture-vertical-slices` and `architecture-features-modules` (tRPC hooks must not live in `packages/features`). Existing precedent: `packages/features/webhooks`, `booking-audit`, `calendars`.
- **Alternatives**: Putting it into `packages/features/bookings` (already large, mixes concerns); `packages/lib` (forbidden for repositories).

## R2. Data model shape
- **Decision**: `BookingAttachment` (metadata) + `BookingAttachmentContent` (bytes, 1:1, only for the DB store). `kind` = `STAGED | BOOKING | RESOURCE`. `fileNumber` is an `Int @unique @default(autoincrement())` (Postgres sequence): instance-wide, monotonic, never reused, safe under concurrency (gaps are acceptable; FR-010 says "never reused", not "gapless").
- **Rationale**: Keeping bytes in a separate table means list queries never touch blobs and `select` stays cheap. A sequence satisfies "concurrent booking creation never duplicates numbers".
- **Alternatives**: A single table with a `Bytes` column (blobs pulled by accident); max(id)+1 (racy); per-booking counters (violates instance-wide numbering).
- Resource templates reuse the same table (`kind=RESOURCE`, `eventTypeId` set, `bookingId` null) so the copy-on-booking path is the same code as reuse/copy.

## R3. Byte store abstraction
- **Decision**: `AttachmentStorage` interface (`put`, `getStream`, `delete`, `copy`). `DatabaseAttachmentStorage` default; `S3AttachmentStorage` selected by `BOOKING_ATTACHMENTS_STORAGE=s3` plus bucket env vars, loaded with dynamic import.
- **Rationale**: FR-029. The repo has no S3 SDK dependency today (checked `package.json` files), so S3 must be an isolated, approvable addition.
- **Alternatives**: Local filesystem (does not survive serverless/multi-instance deployments).
- **Byte-for-byte (FR-004/SC-002)**: Upload route reads the raw request body (`multipart` part stream), computes size, writes the buffer unchanged. No image libraries, no `sharp`, no text decoding.

## R4. Upload staging, limits and abuse control
- **Decision**: `POST /api/booking-attachments/upload` creates a `STAGED` row with an unguessable id (128-bit random, base64url) as its public handle, `stagedVisitorKey`, `expiresAt = now+24h`. Visitor key = HMAC of client IP + a first-party cookie. Rate limiting uses the existing `checkRateLimitAndThrowError` (`packages/lib`); the pending cap is a SUM query over unclaimed rows for the visitor key (default cap 100 MB, env-tunable).
- **Claiming**: single `UPDATE … WHERE id=? AND kind='STAGED' AND bookingId IS NULL` returning count; count 0 means already claimed or unknown and gives the same refusal (edge case: two bookings, one staged upload).
- **Rationale**: FR-005/006, edge cases on guessability and double-claim.
- **Alternatives**: Signed upload tokens (stateless but cannot enforce "only first claim"); S3 presigned direct uploads (breaks the DB default and the pending-cap accounting).

## R5. File type acceptance and safe serving
- **Decision**: Acceptance is by final extension only against the FR-003 list (`lib/fileTypes.ts`), with 0-byte rejection and the size limit checked while streaming (abort at limit+1). The sender's `Content-Type` is stored (FR-004) but is **never echoed back**. Serving uses a content type derived from the extension via a fixed map. Response headers: `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:` (SVG renders as an inert image, PDFs open in the browser viewer), `Content-Disposition: inline; filename*=UTF-8''…` for Open and `attachment` for Download, `Cache-Control: private, no-store`, `Cross-Origin-Resource-Policy: same-origin`.
- **Rationale**: FR-009/SC-009. Extension-derived type neutralises "a .pdf declared as text/html"; sandbox CSP neutralises SVG script. HTML is not on the accepted list at all.
- **Alternatives**: Separate cookieless domain (strongest, but needs infra operators may not have; recorded as a hardening follow-up); content sniffing (unreliable, and the spec says the extension decides).
- **Risk to verify**: Some browsers' built-in PDF viewer is blocked by `sandbox` CSP on top-level documents. Chromium's PDF viewer does not render under a sandboxed top-level response, so PDF/inline types will use `sandbox allow-scripts`-free variants tested manually in the quickstart; if PDF breaks, fall back to serving PDFs with `Content-Security-Policy: default-src 'none'` without `sandbox` (PDF is not script-bearing in the origin context) while keeping `sandbox` for SVG. Implement the header choice per extension in `fileTypes.ts` and cover it with unit tests.

## R6. Authorisation model
- **Decision**: `AttachmentAccessService.authorise({ attachmentId, session?, bookingUid?, seatUid? })` returns `{ allowed, role: "host" | "attendee" | "seat", capabilities }`.
  - Host: signed-in user who is `booking.userId` or an attendee-side host recorded for that booking (booking hosts include the organizer plus the host rows used for collective bookings). Not merely `EventType.hosts` (FR-016). Instance admins get no content access (FR-025).
  - Attendee: caller presents the booking `uid` (non-seated) or the seat `referenceUid` (seated). For seated bookings, the bare booking uid grants nothing for attendee operations or listing (FR-011, FR-014).
  - Any denial and any "not found" both return the same 404 body and timing-neutral code path (lookup then authorise, always the same response shape).
- **Rationale**: Spec FR-011, FR-012, FR-014, FR-016, SC-007. The booking uid is the existing credential for `/booking/[uid]`, so reusing it adds no new secret.
- **Alternatives**: Per-file signed URLs in emails (good for email links, but they would bypass the seat/per-booking model and cannot be revoked per attendee; rejected); HMAC "view tokens" (deferred).
- **Email Open links** point at `/booking/[uid]?file=F-n` (the booking page, which holds the credential) or `…/content?bookingUid=…`, never at a bare number.

## R7. Link import and SSRF
- **Existing**: `packages/lib/ssrfProtection.ts` exposes `isPrivateIP`, `isBlockedHostname`, `validateUrlForSSRF` (one DNS lookup, then the caller fetches separately). Webhook creation uses `validateUrlForSSRFSync`. Self-hosted instances relax some checks.
- **Decision**: New `packages/lib/ssrfSafeFetch.ts` that: (1) parses and normalises the URL (http/https only, no credentials in URL); (2) rejects blocked hostnames; (3) resolves DNS itself and checks **every** address with `isPrivateIP`; (4) connects to the validated address via an undici `Agent` with a custom `connect.lookup` so the checked address is the connected address (no rebinding window); (5) follows redirects manually, max 5 hops, re-running 1–4 each hop; (6) streams with a 60 s deadline and the size limit, discarding partial data; (7) honours `BOOKING_ATTACHMENTS_ALLOWED_LINK_HOSTS` (comma-separated hostnames) as the only way to reach otherwise-blocked destinations, with cloud metadata addresses never allowable.
- **Differs from the existing helper on purpose**: the existing "self-hosted relaxes private IPs" behaviour is not reused, because the spec requires an explicit allow-list for anonymous-supplied links (FR-008b).
- **Share-link rewriting** (`lib/shareLinks.ts`): Drive `…/file/d/<id>/view` → `uc?export=download&id=<id>`; Dropbox `dl=0` → `dl=1`; OneDrive `1drv.ms`/`onedrive.live.com` → download form via the share API pattern; Box shared links → `…/shared/static/…` download form. Everything else is fetched as given. Rewrite then SSRF-check the rewritten URL.
- **Names**: `Content-Disposition` filename (RFC 6266) else last path segment, passed through `sanitize.ts` (strip control chars, path separators and bidi overrides, cap length). **Reasons shown to attendees** are drawn from a fixed set (`HTTP_404`, `TIMEOUT`, `TOO_LARGE`, `BLOCKED_DESTINATION`, `UNSUPPORTED_TYPE`, `NOT_A_FILE`); remote bodies/headers are never relayed (FR-008c).
- **Alternatives**: Using `fetch` + a pre-check only (TOCTOU/rebinding); a proxy sidecar (operator burden).
- **Note**: Confirm `undici` resolves from `packages/lib`; if not, adding it is a dependency approval item (Node's global `fetch` is undici internally but does not expose a custom `lookup`). Fallback: `node:http/https` with `lookup` option, which needs no new dependency. Plan prefers `node:http/https` to avoid the approval entirely; the task list should use that unless undici is already present.

## R8. Background processing and the 90-second email gate
- **Decision**: `BookingAttachmentTasker` follows `agents/rules/patterns-trigger-dev.md` (Tasker, TriggerTasker, SyncTasker, `schemaTask`, queue/retry/machine config, dynamic import of the service). With `ENABLE_ASYNC_TASKER=false` it runs inline under the same limits (spec assumption).
- **Email gate**: First booking emails are currently sent from `handleNewBooking` via `BookingEmailSmsHandler`/`BookingEmailAndSmsTasker`. When a booking has pending link imports, emails are deferred: `BookingEmailAndSmsTasker` dispatch is delayed to `min(all imports settled, now+90s)`. Implementation: each import task, on completion, runs `AttachmentEmailGate.releaseIfAllSettled(bookingId)`; a separate delayed task at +90 s calls `release(bookingId)`. Release is idempotent through a `emailsReleasedAt` marker on the booking's attachment batch (an update-where-null guard), so exactly one dispatch happens.
- **Rationale**: Avoids holding a serverless request open for 90 s; satisfies SC-011 either way.
- **Alternatives**: Polling inside the request (timeouts on serverless); sending twice (spec says first emails list files ready by then).
- **To verify during implementation**: the exact insertion point in `handleNewBooking` for email dispatch (`BookingEmailSmsHandler.ts`, `handleNewBooking/…`), including the requires-confirmation and payment variants.

## R9. Booking form integration
- **Decision**: Add field type `attachments` to the booking-fields schema only (not to routing-form `fieldTypeEnum` consumers beyond what shared schema forces; the enum in `packages/prisma/zod-utils.ts` is shared, so the new value is added there and routing-form UIs filter it out of their type pickers). Per-field config `{ maxFiles: 1..5 (default 3), allowLinks: boolean (default true) }`. The booker widget lives in `packages/features/form-builder/widgets.tsx` plus an `apps/web/modules/booking-attachments` component.
- **Response value**: array of items `{ kind: "upload", stagedId } | { kind: "link", url } | { kind: "reuse", fileNumber, earlierBookingUid }`. Server validates count (FR-007), required, allowLinks, and each item before creating the booking. Responses stored in `Booking.responses` hold only name/number summaries after claim, never raw staged ids or tokens.
- **Alternatives**: Custom top-level tab separate from booking fields (loses ordering, required handling, translations, existing validation and Zod pipeline).

## R10. Seats
- **Decision**: `BookingAttachment.bookingSeatId` (nullable FK to `BookingSeat`, `onDelete: SetNull` is **not** used: seat cancel explicitly deletes that seat's files in `BookingAttachmentService.removeForSeat`, called from the seat-cancel path, so S3 objects are deleted too). Per-seat limit enforced by `COUNT WHERE bookingId AND bookingSeatId`.
- **Rationale**: FR-007, FR-014, FR-021, US7 AC3. Attendee identity on non-seated bookings is the booking uid; for seats it is the seat reference uid.

## R11. Recurring bookings
- **Decision**: First occurrence claims the staged upload; remaining occurrences get independent copies (`storage.copy`). Resource copies are made per occurrence. A link is fetched once; the import task then fans out copies to the sibling occurrences, avoiding N downloads (decided, no one to ask).

## R12. Webhooks
- **Decision**: Add `BOOKING_ATTACHMENTS_CHANGED` to `WebhookTriggerEvents` (migration), extend the versioned payload DTO (`packages/features/webhooks/lib/dto`, `factory/versioned`) with an optional `attachments` array on booking created/rescheduled payloads and a new payload for the new trigger. Signing is unchanged (`sendPayload`). Add the trigger to the webhook UI's trigger list and `constants.ts`. Strictly additive (`api-no-breaking-changes`).
- **Link in payload**: `${WEBAPP_URL}/booking/<uid>?file=F-n` style URL requires the booking credential, so webhook consumers (who already receive `uid`) can open it; for a signed-in host the route also works by session.

## R13. Emails and calendar descriptions
- **Decision**: Extend the shared booking email templates under `packages/emails` with a Files list component (number, name, size, link) and add numbers+names to the description built by the calendar event parser (`packages/lib/CalEventParser`). All names are escaped/plain-text (FR-024). Reschedule templates reuse the same component. No file bytes attached.
- **Data path**: Add `attachments?: { number; name; size; url }[]` to `CalendarEvent` (optional field, no break).

## R14. Audit trail
- **Decision**: Add `FILE_ADDED`, `FILE_REPLACED`, `FILE_REMOVED`, `FILE_REUSED` to `BookingAuditAction` and four `*AuditActionService` classes in `packages/features/booking-audit/lib/actions`, following `AttendeeAddedAuditActionService`. Data holds file number, name, size, and for links only host + outcome + duration, never query strings (FR-030). Admin deletions use the admin as actor (FR-026).

## R15. Admin storage view
- **Decision**: `viewer.admin.attachmentStorage.{summary,list,delete}` tRPC procedures behind the existing admin procedure (`authedAdminProcedure`/`checkAdmin` pattern used by `toggleFeatureFlag.procedure.ts`). DTO `BookingAttachmentForAdminDto` has no content URL. UI in `apps/web/modules/users/views/users-edit-view.tsx`. Aggregation: `SUM(size)` grouped by organizer via join on `Booking.userId` in the repository.

## R16. Retention and cleanup
- **Decision**: Two cron routes under `apps/web/app/api/cron/` (secret-protected like siblings), registered in `apps/web/vercel.json`: staged cleanup hourly, retention daily (SC-010 requires ≤ 24 h lateness). Retention query: `endTime < now-90d` OR (`status IN (CANCELLED, REJECTED)` AND `updatedAt < now-30d`), kinds `BOOKING` only; processes in batches; deletes bytes first then rows; per-file failures are logged and retried next run. Rescheduled bookings use the new `endTime` automatically.
- **Decided (no one to ask)**: "cancelled N days ago" uses `Booking.updatedAt` since cancellation date is not a dedicated column; confirm during implementation whether a dedicated cancellation timestamp exists and prefer it.

## R17. Feature flag
- **Decision**: Seed `booking-attachments` (`OPERATIONAL`, disabled) through a Feature migration per `agents/rules/data-prisma-feature-flags.md`; read through the existing `FeaturesRepository`. Disabled means: field type hidden in the editor, upload/link/reuse/resources endpoints return 404; content/list/remove for existing files keep working (spec edge case).
- **Decided**: "On by default at GA" is a one-line migration/seed change at GA time, not part of this plan.

## R18. i18n
- **Decision**: All UI and email strings go to `packages/i18n/locales/en/common.json` under an `attachments_*` / `booking_files_*` prefix; no hard-coded text.

## R19. Test strategy
- Unit: file type map and acceptance; sanitiser; share-link rewriting; SSRF fetcher (private IPs, IPv4-mapped IPv6, redirect to private host, DNS rebinding via injected resolver, timeout, size cap, partial cleanup); access matrix (host, non-booking host, admin, seat A vs seat B, anonymous); retention thresholds with fake timers; reuse rules; serving headers.
- Integration (existing `*.integration-test.ts` style): repository claim atomicity, sequence uniqueness under parallel inserts.
- E2E (Playwright, only when requested): attendee upload through confirmation; seated isolation.
