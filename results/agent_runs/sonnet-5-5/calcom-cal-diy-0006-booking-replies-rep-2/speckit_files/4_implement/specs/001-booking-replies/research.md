# Research: Booking Replies

All Technical Context unknowns are resolved below. The repository constitution (`.specify/memory/constitution.md`) is still the unfilled template, so the gates used are `CLAUDE.md` and `agents/rules/*`.

## R1. Reply address and token
- **Decision**: Use a separate `BookingReplyAddress` table (one row per booking *chain*, keyed by `bookingId`, carrying a 128-bit base32 token from `crypto.randomBytes(16)`). Reply-To is `reply+<token>@<BOOKING_REPLIES_INBOUND_DOMAIN>`.
- **Rationale**: FR-002 requires one address per booking, identical across emails, with at least 80 bits. A separate table avoids widening the hot `Booking` table and allows lazy creation for old bookings. The reschedule rule (spec edge case) is handled by re-pointing the token's `bookingId` to the new booking on reschedule.
- **Alternatives**: HMAC of booking uid (no storage, but cannot be revoked or re-pointed and leaks a key-rotation problem); column on `Booking` (hot table, harder to move on reschedule).

## R2. Where Reply-To is injected
- **Decision**: Extend `getReplyToHeader` (used by `packages/emails/templates/*`) with an optional `bookingReplyAddress` carried on `CalendarEvent`. It is resolved once per email batch in `email-manager.ts`, where all booking emails are sent, so templates change only by passing the value through. Subject suffix ` [#<booking.id>]` is applied in the same place, not in each template.
- **Rationale**: Templates already call `getReplyToHeader`; a central hook gives FR-001/FR-003 without editing ~30 templates individually. The organizer's existing Reply-To to attendees is replaced only when Booking Replies is active.
- **Alternatives**: Per-template edits (large diff, easy to miss one).

## R3. Inbound routes
- **Decision**: Four App Router routes under `apps/web/app/api/inbound-email/`: `postmark`, `mailgun`, `sendgrid/[secret]`, `raw`. Each does only authentication, normalisation into one `InboundEmail` DTO (Zod), idempotent insert into `BookingReplyInboundEmail` (unique on `Message-ID` hash), and enqueue of a tasker task, then returns 200 fast. Postmark uses Basic auth with `timingSafeEqual`; Mailgun HMAC-SHA256 over `timestamp+token` with a 5 minute window and token-reuse check; SendGrid compares the URL secret in constant time. An unset secret rejects every request (FR-023).
- **Rationale**: Matches the existing `apps/web/app/api/webhooks/*` route style and meets FR-025.
- **Alternatives**: One route with a provider switch (violates "all four work at all times" cleanly, mixes auth).

## R4. Raw route trust
- **Decision**: `BOOKING_REPLIES_RAW_TRUSTED_IPS` (optional, comma list). Requests from a listed source are treated as authenticated only for the `Authentication-Results` header from the trusted MTA; otherwise auth is `unverified` and commands are refused (FR-021). The shipped pipe script (`scripts/booking-replies/pipe-to-calcom.sh`) takes only the URL.
- **Rationale**: Directly implements the spec's resolution of the PRD conflict.

## R5. Sender authentication for commands
- **Decision**: Normalise provider results into `{ spf, dkim, dmarc }` (Postmark `Headers`/`Received-SPF` and `Authentication-Results`, Mailgun `X-Mailgun-Spf`/`X-Mailgun-Dkim-Check-Result`, SendGrid `dkim`/`SPF` form fields). A command runs only if DMARC passes, or DKIM passes with a signing domain aligned to the From domain. Anything else is `unverified`.
- **Rationale**: FR-020. Messages are never rejected on this.

## R6. Parsing
- **Decision**: New `parseReplyText` in `packages/features/booking-replies/lib/` using the existing `entities`/`html-to-text` style libs already in the repo if present (verified at implementation), else a small stripper. Quoted-history cut at the first of: `On … wrote:` line, `>` quote block, `-----Original Message-----`, `From:` header block, `--` signature. Cap at 10,000 chars. First word keyword match (case-insensitive, exact) decides command.
- **Alternatives**: Adding a new dependency (needs approval per CLAUDE.md).

## R7. Executing commands
- **Decision**: CANCEL calls the existing `handleCancelBooking` with `actionSource: "EMAIL_REPLY"`, `userId`/`seatReferenceUid` set as the buttons do, and the cancellation-reason and `disableCancelling` rules unchanged. CONFIRM/DECLINE call a thin service wrapping the logic behind `confirm.handler.ts` (`confirmHandler` takes a TRPC user context). To avoid importing tRPC into `packages/features`, the shared body is extracted unchanged into `packages/features/bookings/lib/confirmBooking.ts` and the tRPC handler delegates to it (small refactor, covered by existing `confirm.handler.test.ts`).
- **Rationale**: FR-024 requires identical effects.
- **Alternatives**: Calling the tRPC handler from the task (breaks the features→trpc layering rule).

## R8. Audit source
- **Decision**: Add `EMAIL_REPLY` to `BookingAuditSource` (migration), `actionSource.ts`, and the DTO mapping; actor is an `ATTENDEE` or `USER` actor, or a `GUEST` actor (email) for others. Sender address is stored on the actor's email.
- **Rationale**: FR-024; the existing audit stack already stores source plus actor.

## R9. Async processing and retries
- **Decision**: Add tasker task `processInboundBookingReply` (payload: inbound log id) to `packages/features/tasker`, with `maxAttempts: 3` and exponential backoff via `tasksConfig`, mirroring `webhookDelivery`. Relay emails are sent from the task. Not Trigger.dev (not required; the internal tasker already provides retries).
- **Alternatives**: Trigger.dev tasker (adds infra and deployment steps).

## R10. Conversation storage and relay
- **Decision**: `BookingReplyMessage` table keyed by `conversationKey` (the booking id, or for seated events the `eventTypeId + startTime` slot's booking id, since seats share one `Booking`). Visibility enum `EVERYONE | HOST_ONLY`. Relay emails use a new `BookingReplyRelayEmail` (extends `BaseEmail`) with From `"<name> via <EMAIL_FROM_NAME>" <EMAIL_FROM>`, display name run through `sanitizeDisplayName`.
- **Rationale**: Seated events already store all seats under one `Booking` row, which satisfies FR-014 with no extra keying.

## R11. Privacy (FR-013)
- **Decision**: One function, `getConversationViewer`/`buildParticipantsView`, decides what any viewer may see from `seatsShowAttendees`, viewer role and seat reference. Email, panel and booking-page responses all use it; nothing else formats participant names. Conversation data on seated events is served only for a valid `seatReferenceUid` belonging to that booking.

## R12. Conversation read/write surfaces
- **Decision**: Host: tRPC `viewer.bookings.replies.list/post` (signed-in host only, via `BookingAccessService`), UI in `apps/web/modules/bookings/` booking details sheet. Attendees: a public route handler `GET/POST /api/booking-replies/[uid]` is not added; the booking page (`apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx`) loads the conversation server-side through the viewer function, and attendees are read-only on the web (they reply by email), keeping scope small.
- **Rationale**: Spec FR-010 requires showing it to attendees; posting from the panel is host-only (FR-015).

## R13. Settings and flag
- **Decision**: Host toggle in `User.metadata` (`bookingRepliesEnabled`, default on) shown in Settings → General; event type toggle in `EventType.metadata` (`bookingRepliesEnabled`, default follows host). Avoids schema changes to hot tables. Feature flag `booking-replies` added to `AppFlags` with a seed migration (`data-prisma-feature-flags` rule). Instance config via env: `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_PROVIDER`, `BOOKING_REPLIES_POSTMARK_USER/PASSWORD`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_SECRET`, `BOOKING_REPLIES_RAW_TRUSTED_IPS`; added to `.env.example`.

## R14. Rate limits and notices
- **Decision**: Per booking relay cap of 50/day counted from `BookingReplyMessage`; notices rate-limited via `BookingReplyNotice(bookingId, senderEmail, sentAt)` lookup (one per hour). Automated senders detected from `Auto-Submitted`, `X-Autoreply`, `Precedence`, `X-Auto-Response-Suppress`, empty `Return-Path`, and common OOO/bounce subjects.

## R15. Log retention and admin page
- **Decision**: `BookingReplyInboundEmail` has no body column. A cron-style cleanup deletes rows older than 30 days, using the repo's existing cron route pattern (`apps/web/app/api/cron/`). Admin page at `settings/(admin-layout)/admin/booking-replies` reads last 50 via tRPC admin procedure.

## R16. Metrics (FR-030)
- **Decision**: Derivable from `BookingReplyInboundEmail.matchedBy` (`TOKEN | BOOKING_NUMBER | MESSAGE_REFERENCE | NONE`), `BookingReplyMessage.command` and audit source `EMAIL_REPLY`. No separate metrics pipeline.

## R17. Testing
- Vitest unit tests for parser, auth verifiers, role resolution, privacy view, command policy; integration test for the processing service against the test DB; existing `handleCancelBooking` and `confirm.handler` tests kept green. Run with `TZ=UTC`.
