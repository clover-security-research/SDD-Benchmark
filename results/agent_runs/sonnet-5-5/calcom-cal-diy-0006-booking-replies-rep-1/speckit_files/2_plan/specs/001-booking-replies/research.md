# Research: Booking Replies

All items from Technical Context are resolved; no `NEEDS CLARIFICATION` remains. Nobody was available to answer questions, so each decision below was made on the evidence found in the repository.

## R-01 Where to store the reply token and messages
- **Decision**: Add nullable `Booking.replyToken String? @unique` (≥ 80 bits: 16 chars of base32 from `crypto.randomBytes(16)`, 128 bits), plus new tables `BookingMessage` and `InboundEmail`.
- **Rationale**: `Booking` has one row per slot and seats hang off it (`BookingSeat`), which matches "one address per booking, shared by all seats" (FR-002) and the per-slot Conversation. A unique index gives an O(1) lookup. Lazy creation on first email satisfies "existing bookings acquire a token next time".
- **Alternatives**: Separate `BookingReplyAddress` table (extra join, no benefit); storing in `Booking.metadata` JSON (not indexable as unique); HMAC-derived token from booking id (no storage, but cannot be revoked or rotated).
- Schema change is an "ask first" item in `CLAUDE.md`; it is unavoidable for persistence.

## R-02 Settings storage
- **Decision**: Host switch in `User.metadata.bookingReplies` and event-type switch in `EventType.metadata.bookingReplies` (both default on, event type follows host unless explicitly `false`); extend `userMetadata` and `eventTypeMetaDataSchema` zod schemas in `packages/prisma/zod-utils.ts`.
- **Rationale**: Avoids two more columns/migrations for boolean flags; both models already carry validated metadata. Enabled check = flag on ∧ inbound domain set ∧ host ≠ false ∧ eventType ≠ false.
- **Alternatives**: Dedicated columns (cleaner querying, but we never query by them).

## R-03 Reusing cancel / confirm so commands behave like the buttons
- **Decision**: CANCEL calls `BookingCancelService.cancelBooking` (`packages/features/bookings/lib/handleCancelBooking.ts`) with `uid`, `cancellationReason`, `cancelledBy` = sender address, `seatReferenceUid` for seat attendees, and `actionSource: "EMAIL_REPLY"`. CONFIRM/DECLINE call the same confirm logic used by `confirmHandler` (`packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`) and the magic-link route.
- **Rationale**: FR-010 requires identical emails, webhooks, refunds, workflows. The confirm logic currently lives in a tRPC handler (it has a `TODO: Convert it to a service`); `packages/features` may not import `@calcom/trpc`. Therefore the first step is extracting the body of `confirmHandler` into a `BookingConfirmService` in `packages/features/bookings` that both the tRPC handler and the new command service call (pure refactor, covered by existing `confirm.handler.test.ts`).
- **Restrictions** (ended, already cancelled/confirmed, `disableCancelling`, reason required by role) are enforced by those paths; the command service pre-checks the same conditions only to produce a precise sender notice, never to bypass.
- **Alternatives**: Calling the tRPC handler from features (violates architecture rule); duplicating logic (violates FR-010).

## R-04 Booking history ("source: email reply")
- **Decision**: Add `"EMAIL_REPLY"` to `ActionSourceSchema`/`ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts`, and pass it through the existing audit producer with the sender's email as the actor (guest-style actor, see `makeActor.ts`). The Conversation message also stores the command and outcome.
- **Rationale**: Existing audit service already records cancelled/accepted/rejected with a source; only a new source value is needed. The `source` column is DB-stored as a string-enum, so check `BookingAudit` schema/migration for an enum type during implementation (if it is a Postgres enum, add a migration value in PR1).

## R-05 Parsing the reply
- **Decision**: `mailparser` for raw MIME (Direct, SendGrid raw mode); provider-parsed fields otherwise. HTML-only → text with `html-to-text`. Quote/signature removal implemented in `ReplyParserService` (own small, unit-tested rules: lines beginning with `>`, "On … wrote:" / "Am … schrieb:" / Outlook `From:/Sent:` headers, `-- ` signature delimiter, and the relayed-mail separator line we emit). Command = first word of extracted text, case-insensitive, trailing punctuation tolerated (FR-007).
- **Rationale**: Third-party reply-parser libraries are unmaintained; the rule set is small and testable. We control the separator we emit, which makes our own relays reliable to strip.
- **Alternatives**: `email-reply-parser` ports (stale, English-centric).

## R-06 Asynchronous processing
- **Decision**: Webhook routes verify, insert an `InboundEmail` row (status `queued`, unique on provider message-id for dedup), and `tasker.create("processInboundEmail", { inboundEmailId }, { maxAttempts: 3 })`. Relay emails are sent from a second task `relayBookingMessage` per recipient batch so one bad recipient does not retry the rest.
- **Rationale**: `packages/features/tasker` already provides retries with backoff and is used by `bookingAudit`/`sendAwaitingPaymentEmail`; works for self-hosters without Trigger.dev. The payload carries only the row id (no body in the task table), keeping bodies out of logs (FR-026). Raw body is held in the `InboundEmail.rawPayload` column only until processed, then nulled.
- **Alternatives**: Trigger.dev tasker (adds an operator dependency; fine later); processing inline (violates FR-024).

## R-07 Authentication corroboration for commands (FR-020)
- **Decision**: Normalise to `{ spf, dkim, dmarc: "pass" | "fail" | "none" }` plus the aligned domain: Postmark `Headers[Received-SPF]` + `Authentication-Results`; Mailgun `X-Mailgun-Spf`, `X-Mailgun-Dkim-Check-Result`; SendGrid `SPF`, `dkim` fields; Direct: topmost `Authentication-Results` header whose authserv-id equals `BOOKING_REPLIES_DIRECT_AUTHSERV_ID`. Corroborated = DMARC pass, or (DKIM pass with `header.d` aligned to From domain), or (SPF pass with envelope domain aligned). Anything else = not corroborated. Headers from the sender's own message are never trusted for Direct unless the authserv-id matches (stripped/added by the operator's MTA).
- **Rationale**: Matches the spec's "as reported by the provider or operator's mail server".

## R-08 Direct route trust (spec assumption, left for planning)
- **Decision**: `POST /api/inbound-email/direct` accepts raw `message/rfc822` only from client IPs inside `BOOKING_REPLIES_DIRECT_TRUSTED_CIDRS` (comma list; empty or unset → reject all). Client IP via existing `packages/lib/getIP.ts`; docs state that behind a reverse proxy the proxy must overwrite `x-forwarded-for`. The shipped pipe script (`cal-inbound-pipe.sh`) contains only the URL, no key.
- **Rationale**: Satisfies "explicitly trusted sources, no shared key in script, not open to the internet" and fails closed. Common setup: Postfix on the same host posts to `http://127.0.0.1:3000/...`.
- **Alternatives**: Shared bearer key (spec says script stays key-free); mTLS (heavy for self-hosters).

## R-09 New dependencies
- **Decision**: Add `mailparser` and `html-to-text` (plus types) to `packages/features`.
- **Rationale**: Correct MIME and HTML handling are security-sensitive and should not be hand-rolled. Flagged as "ask first" in `CLAUDE.md`; recorded here and in PR description as the reviewable decision. Fallback if rejected: provider-parsed text fields only, with Direct route restricted to text/plain parts using a minimal in-house parser.

## R-10 Reply-To and subject changes on existing emails
- **Decision**: Extend `packages/lib/getReplyToHeader.ts` (or a new sibling helper called from the same sites) so that when replies are enabled the header becomes only the booking reply address; otherwise behaviour is unchanged. `customReplyToEmail` keeps priority only when replies are disabled. Subject suffix ` [#<booking.id>]` is added in one shared helper used by all attendee/organizer booking email templates in `packages/emails/templates` (not workflow-authored emails). `CalendarEvent` gains optional `bookingReplyAddress` and `bookingId`, populated where the event is built.
- **Rationale**: Today Reply-To lists organizer/attendee addresses; replies would go to people directly, bypassing the Conversation. FR-001 requires one address. Existing hide-organizer-email semantics are preserved because the address reveals nobody.
- **Risk**: Behaviour change for hosts relying on Reply-To to an attendee's mailbox; mitigated by the host/event-type off switch and flag default-off.

## R-11 Visibility on seated events with hidden attendees (FR-016)
- **Decision**: A single `BookingConversationService.getVisibilityContext(booking, viewer)` decides display names; every consumer (panel query, relay email, notices) goes through it. Hidden-attendee case: sender shown as "An attendee", participant line = host + count. Booking page access reuses the existing seat reference / host-session checks from `booking/[uid]`; without a valid `seatReferenceUid` and not host → panel not rendered and the tRPC query returns an authorization error.
- **Rationale**: One code path prevents leaks (SC-005).

## R-12 Admin page, log retention, rate limits
- **Decision**: Admin page under `settings/(admin-layout)/admin/booking-replies` (admin layout already restricts to instance admins; tRPC procedure uses `authedAdminProcedure`). Log purge as `/api/cron/inbound-email-cleanup` with a GitHub workflow like `cron-bookingReminder.yml` (deletes rows older than 30 days; also nulls any leftover `rawPayload`). Notice rate limit uses `packages/lib/rateLimit.ts` keyed by recipient address (e.g., 3/hour), daily relay cap counted from `BookingMessage.relayedAt` per booking.

## R-13 Duplicate delivery
- **Decision**: Dedup key = `(provider-independent Message-ID header)`, falling back to hash of `(from, to, subject, date)`; unique index on `InboundEmail.dedupeKey`; insert conflict → return 200 and stop.

## R-14 Feature flag
- **Decision**: Add `"booking-replies"` to `AppFlags`, seed with a migration following `agents/rules/data-prisma-feature-flags.md` (default `enabled=false`). Effective-enabled check also requires `BOOKING_REPLIES_INBOUND_DOMAIN` (FR-023).
