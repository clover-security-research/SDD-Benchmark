# Phase 0 Research: Booking Replies

No `NEEDS CLARIFICATION` markers remain. Each item below records a decision made without a human available; items marked **needs review** should be confirmed at PR review.

## R-1 Where the new state lives (schema change) — needs review
- **Decision**: Add Prisma models `BookingMessage` and `InboundEmailRecord`; add `Booking.replyToken` (unique, nullable), `User.bookingRepliesEnabled` (default true), `EventType.bookingRepliesEnabled` (default true); add `BookingAuditSource.EMAIL_REPLY`; seed `Feature` row `booking-replies` (see `agents/rules/data-prisma-feature-flags.md`).
- **Rationale**: Messages and the inbound log need querying, retention deletes and cascade on booking delete (FR-042); a unique indexed token must be looked up on every inbound email. JSON metadata cannot be indexed uniquely.
- **Alternatives**: Store toggles in `User.metadata`/`EventType.metadata` JSON (no migration, but unindexed and untyped; acceptable for toggles but inconsistent with a typed enum value needed anyway). Rejected for consistency; toggles are two cheap columns.
- **Seats**: one token per booking row. Seated slots share one `Booking` row in Cal.diy (attendees are children via `BookingSeat`), so "per slot" equals per booking. No extra key needed.

## R-2 Token format
- **Decision**: 16 random bytes → base32 lowercase (26 chars, 128 bits ≥ the 80-bit minimum in FR-003), via `crypto.randomBytes`. Address `reply+<token>@<domain>`. Lookup by exact unique index; lazily created on first email for older bookings (idempotent `updateMany where replyToken is null`).
- **Alternatives**: HMAC of booking id (no storage, but cannot revoke and leaks if secret rotates). Rejected.

## R-3 Email parsing libraries — new dependencies, needs review
- **Decision**: Use `mailparser` (`simpleParser`) for the direct/raw route and `html-to-text` for HTML-only bodies; hand-written quote/signature stripping (`parseReplyText`) covering `>` quoting, "On … wrote:", Outlook `From:/Sent:` headers, `-- ` signatures and `________` separators.
- **Rationale**: RFC 822/MIME parsing and HTML→text are security-sensitive and error-prone to hand-roll. Neither package is currently a dependency (checked root, packages and apps/web package.json).
- **Alternatives**: `postal-mime` (smaller, ESM-only, workers friendly) and `email-reply-parser` ports. `mailparser` chosen for maturity; revisit if bundle size matters. Postmark/Mailgun/SendGrid already deliver parsed fields, so `mailparser` is only needed for SendGrid "raw" mode and the direct route.

## R-4 Async processing and retries (FR-039)
- **Decision**: Route Handler authenticates, normalises, inserts `InboundEmailRecord` (status `queued`, unique `(provider, providerMessageId)` or Message-ID hash for idempotency), enqueues Tasker task `processInboundEmail` with `referenceUid = record.id`, `maxAttempts: 4` (1 try + 3 retries), then returns 200. The existing Tasker repository increments attempts and reschedules; the task handler sets exponential `scheduledAt` for the next attempt.
- **Rationale**: Reuses the DB Tasker already driven by `/api/tasks/cron`; avoids Trigger.dev dependency for self-hosters.
- **Alternatives**: Trigger.dev tasker pattern (`agents/rules/patterns-trigger-dev.md`) — rejected as optional and unavailable to self-hosters; `after()` from Next — no retries.
- **Idempotency**: duplicate delivery hits the unique key → handler returns 200 without enqueuing; processor also guards on `BookingMessage.providerMessageId` unique per booking.

## R-5 Provider authentication (FR-034..036)
- **Postmark**: HTTP Basic auth, password compared constant-time (`crypto.timingSafeEqual` on equal-length digests) to `BOOKING_REPLIES_POSTMARK_SECRET`. Verified sender signal: `Headers` `Received-SPF`/`Authentication-Results` (dkim=pass or spf=pass aligned with From domain).
- **Mailgun**: `HMAC_SHA256(signingKey, timestamp + token)` hex equals `signature`; reject if `|now − timestamp| > 5 min`; (optional) reject reused `token` via the record unique key. Verified signal: Mailgun `X-Mailgun-Spf`/`X-Mailgun-Dkim-Check-Result` fields.
- **SendGrid Inbound Parse**: secret in URL path/query (`?key=`), constant-time compare. Verified signal: `dkim` and `SPF` form fields (`{@domain.com : pass}` / `pass`) matching the From domain.
- **Direct**: raw RFC822 body. Optional `BOOKING_REPLIES_DIRECT_SECRET` (Bearer header) and optional `BOOKING_REPLIES_DIRECT_ALLOWED_IPS` CIDR list. Treated as verified only if one of them is configured and passed (FR-036/037); otherwise `Authentication-Results` is ignored because it is attacker-controlled.
- Unset secret ⇒ route returns 401 for everything (FR-035).
- **Verified rule** (`verifiedSender.ts`): `true` iff provider-reported auth result is pass AND the authenticated domain equals the From address domain; or restricted direct route. Result stored on `InboundEmailRecord.authResults` (FR-038).

## R-6 Running commands "like the button" (FR-013..017) — key design choice
- **Cancel**: call existing `handleCancelBooking` (`packages/features/bookings/lib/handleCancelBooking.ts`) with `bookingData {uid, cancellationReason, cancelledBy: senderEmail, seatReferenceUid? , allRemainingBookings?}`, `userId/userUuid` of the host when sender is host, none when attendee (same as the public Cancel link, which has no session), and `actionSource: "EMAIL_REPLY"`. All fees, refunds, webhooks, workflows are inherited; refusals (`HttpError`) map to FR-015 notices. Needs a small additive change to accept the new audit source/actor; attendee actor is `ATTENDEE`/`GUEST` AuditActor, host actor `USER`.
- **Seat attendee**: resolve `BookingSeat.referenceUid` for the sender's Attendee row and pass as `seatReferenceUid`; host omits it.
- **Confirm/Decline**: `confirmHandler` lives in `packages/trpc` (features may not import trpc) and requires a session `ctx.user`. Extract its body into `packages/features/bookings/services/BookingConfirmService.ts` (`confirm({ bookingId, confirmed, reason, actor, source })`), have the tRPC handler delegate to it (behaviour-preserving, covered by existing `confirm.handler.test.ts`), and call it from `ReplyCommandService` with the host's user record. Authorization = sender classified as host AND verified; booking owner (`booking.userId`) only (spec edge case on team hosts).
- **Alternatives**: calling the tRPC handler via a caller from a Route Handler (violates layering and needs a faked session); re-implementing cancel/confirm (violates SC-004).
- **Audit**: add `EMAIL_REPLY` to `BookingAuditSource`; record via existing `booking-audit` producer service behind the `booking-audit` flag, plus always store command and outcome on `BookingMessage` (FR-016) so history is complete when the audit flag is off.

## R-7 Matching order (FR-005, FR-023)
- **Decision**: (1) parse `To`/`Delivered-To`/`X-Original-To` for `reply+<token>@domain`; (2) subject regex `\[#(\d+)\]\s*$` (after stripping `Re:`/`Fwd:`); (3) `In-Reply-To`/`References` matched against `BookingMessage.relayMessageId`/`providerMessageId` and `Booking.emailMessageIds` (outbound Message-IDs of system emails, capped at 50).
  Number-only matches set `matchedBy = NUMBER` and require sender ∈ {host, attendee, guest}; otherwise drop + log silently (no notice, no host message).
- Token match always trusted for routing; sender classification is separate.

## R-8 Sender classification and visibility
- Host = case-insensitive match to `User.email` or the user's `VerifiedEmail` rows (secondary emails); attendee/guest/seat = match on `Attendee.email` for the booking (guest vs attendee: first attendee is "attendee", additional are "guest"; both share permissions). Host wins when both match.
- Visibility is computed in `BookingConversationService` (single place), never in the UI: each `BookingMessage` has `visibility` (`ALL_PARTICIPANTS | HOST_ONLY`); display names are rewritten per viewer using `eventType.seatsShowAttendees` and `hideOrganizerEmail`-style rules to "Another attendee"; command-actor addresses only shown to host (FR-029).

## R-9 Attendee access to the Conversation (FR-018, FR-028)
- **Decision**: Expose via a public tRPC procedure (or Route Handler) that takes the same credentials the booking page already requires: booking `uid` (+ `seatReferenceUid` for seated events, validated to belong to that booking and resolving the viewer's attendee). Reuse the page's existing `getServerSideProps` checks. Only returns messages with `visibility = ALL_PARTICIPANTS` and the viewer's slot. Host uses an authenticated procedure guarded by booking access service (`BookingAccessService`).
- Posting from the panel: host-only via authenticated procedure (FR-022); attendees reply by email (no attendee composer in scope).

## R-10 Relay emails (FR-019, FR-020, FR-027)
- New `BookingReplyRelayEmail` (BaseEmail subclass) per recipient; `from` = `EMAIL_FROM` with display name `"<name> via Cal.diy"`; `replyTo` = booking address; subject `"<name> via Cal.diy: <first line of body>"` (truncate 100). Plain-text body rendered escaped (React email escapes by default; text part never HTML-interpolated). Set `Message-ID` we generate (stored for R-7) and `In-Reply-To` to the inbound message id.
- Auto-reply guard headers on our own mail: `Auto-Submitted: auto-generated` on notices only (not relays).
- Rate limit (FR-025): count of `BookingMessage` rows with `relayedAt` today for the booking; ≥50 ⇒ store with `relayStatus=HELD`. Notice rate limit (FR-026): unique key `(bookingId|tokenHash, senderEmail, day)` in `InboundEmailRecord.noticeKey` checked before sending.

## R-11 Auto-reply and loop detection (FR-024)
- Ignore when any of: `Auto-Submitted` ≠ `no`, `X-Auto-Response-Suppress` present, `Precedence: bulk|junk|list|auto_reply`, `X-Autoreply`/`X-Autorespond`, empty `Return-Path: <>`, From local part `mailer-daemon|postmaster`, `multipart/report`, or subject prefixes (Out of Office, Automatic reply, Undeliverable). Status `ignored`.

## R-12 Settings gate and flag (FR-006, FR-031, FR-033)
- `BookingReplySettingsService.isEnabledForBooking(booking)` = env inbound domain set AND feature flag `booking-replies` enabled (existing `FeaturesRepository`) AND `user.bookingRepliesEnabled` AND `eventType.bookingRepliesEnabled !== false`. Used by outbound (address issued?) and inbound (notice?).
- Team event types: host = booking owner's setting.

## R-13 Config (env)
`BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_PROVIDER` (`postmark|mailgun|sendgrid|direct`, informational for admin page/instructions only; all routes stay live), `BOOKING_REPLIES_POSTMARK_SECRET`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, `BOOKING_REPLIES_SENDGRID_KEY`, `BOOKING_REPLIES_DIRECT_SECRET`, `BOOKING_REPLIES_DIRECT_ALLOWED_IPS`. Added to `.env.example`. Secrets never returned by admin procedures (admin page shows only "configured / not configured").

## R-14 Retention and cleanup (FR-041, FR-042)
- `BookingMessage.bookingId` FK `onDelete: Cascade`. Inbound records purged by extending the existing `tasker.cleanup()` path (`packages/features/tasker/api/cleanup.ts`, already scheduled via cron) with `deleteMany({ createdAt < now-30d })`. Logger calls log ids/status only, never bodies.

## R-15 Metrics (FR-043)
- Structured log lines (`logger.getSubLogger({prefix:["booking-replies"]})`) with a stable `event` field (`matched_by`, `command`, `relay_sent`, `relay_failed`, `provider`) plus the queryable `InboundEmailRecord` and `BookingMessage` tables; no new metrics infrastructure.

## R-16 Reply text parsing and commands (FR-007, FR-008, FR-011)
- Order: prefer `text` part; else html→text; strip quoted/signature; trim; cap 10,000 chars with `truncated` flag; first token after leading whitespace compared case-insensitively to CANCEL|CONFIRM|DECLINE (word boundary, so "cancelled" is not a command); reason = rest of first line, trimmed, max 500 chars. Attachment count from provider fields / MIME parts → body note "N attachment(s) was/were not included" (i18n pluralised).

## R-17 Rescheduled bookings (edge case)
- Reschedule creates a new booking (existing behaviour) with `rescheduledBy`/`fromReschedule`. Processor detects `booking.status = CANCELLED` AND a booking exists with `fromReschedule = booking.uid` ⇒ send "booking was moved" notice and refuse commands.
