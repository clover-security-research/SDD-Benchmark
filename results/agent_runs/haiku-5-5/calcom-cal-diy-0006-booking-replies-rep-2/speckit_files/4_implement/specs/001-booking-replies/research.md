# Research: Booking Replies

**Feature**: 001-booking-replies | **Date**: 2026-12-24

Each decision below was made without a stakeholder answer, as the planning run requires. Items marked **REVIEW** need a human check at the design review.

## R-1 Conversation scope on seated events

- **Decision**: The Conversation belongs to the `Booking` row. A seated time slot is one `Booking` with many `BookingSeat` rows (`BookingSeat.bookingId`, `packages/prisma/schema.prisma` ~line 1330), so one `Booking` already equals one time slot.
- **Rationale**: Resolves spec FR-012 with no new grouping concept. Messages from one slot naturally stay out of other slots.
- **Alternatives considered**: A separate "conversation" key per event type and start time. Rejected: it duplicates the slot identity that `Booking` already has, and it could drift from it.

## R-2 Seat-level CANCEL

- **Decision**: A CANCEL from a seat attendee calls `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`, which already cancels a single seat and sends `sendCancelledSeatEmailsAndSMS`. The slot is not cancelled. If that service refuses (for example the seat cannot be found), the sender gets the refusal reason.
- **Rationale**: Resolves the open question in spec Assumptions ("CANCEL on a seated event"). The planning phase had to confirm per-seat cancellation exists. It does.
- **Alternatives considered**: Refusing all seat CANCEL commands. Rejected: the seat-cancel path already exists, so refusing would waste a working capability.

## R-3 Reply token and address

- **Decision**: `Booking.replyToken` is a random, URL-safe token of 16 bytes (about 22 characters), unique, generated when the first booking email is sent after the feature is on. Address: `reply+<replyToken>@<BOOKING_REPLIES_INBOUND_DOMAIN>`. Subject suffix: ` [#<booking.id>]`.
- **Rationale**: Matches FR-001 to FR-003 and the "no retroactive tokens" assumption. A 16-byte random token is not guessable. The `+` form keeps the token even when a provider strips the subject.
- **Alternatives considered**: Using `booking.uid` as the token. Rejected: the uid appears in public URLs, so anyone holding a booking link could send replies as that booking's participants.

## R-4 Parsing and new dependencies (REVIEW, approval required)

- **Decision**: Need a MIME parser for the direct route (raw RFC 5322) and an HTML-to-text converter for HTML-only replies (spec FR-005). Neither exists in the repo (checked: no `mailparser`, `postal-mime`, `mailsplit` in any `package.json`). Proposed: one MIME parser (`postal-mime`, pure JavaScript, no native code) and reuse of an existing HTML-to-text helper if one is present, otherwise a small tag stripper. **Do not install until approved**, as `CLAUDE.md` requires.
- **Rationale**: Parsing MIME by hand is an error-prone way to handle untrusted input.
- **Alternatives considered**: `mailparser` (heavier, more dependencies). Hand-written MIME parser (rejected for security reasons).

## R-5 Authentication per provider

- **Postmark**: HTTP basic auth on the webhook URL, username and password from env, compared with a constant-time function. Postmark does not sign payloads.
- **Mailgun**: HMAC-SHA256 over `timestamp + token` with the account signing key. Reject if the timestamp is more than 10 minutes old, and reject a reused `token` within the window.
- **SendGrid**: Inbound Parse does not sign requests. Use a high-entropy secret in the route query string, compared in constant time. Documented on the admin page.
- **Direct**: No secret (FR-032). Gates are: the token must match a booking (otherwise ignored), a body-size cap, and per-IP rate limit via the existing `checkRateLimitAndThrowError`.
- **Rationale**: Each provider's capabilities differ. The spec allows this (FR-031).
- **Alternatives considered**: Using provider SPF/DKIM results to accept replies. Rejected by FR-035. Those results are only logged.

## R-6 Acknowledge first, process after

- **Decision**: The route authenticates, parses the payload to a `NormalizedInbound`, inserts an `InboundEmail` row with status `QUEUED` (unique on `(provider, providerMessageId)`), enqueues `booking-replies.process-inbound`, and returns `200`. Duplicate inserts are recorded as ignored (FR-023). Processing happens in the task.
- **Rationale**: FR-040 (ack quickly) and the no-loss rule: the raw payload is persisted before acknowledgement, so a crash leaves a queued row that a retry can pick up.
- **Alternatives considered**: Processing inline in the route. Rejected: slow providers time out and resend.
- **Sync fallback**: when `ENABLE_ASYNC_TASKER` is `"false"`, the sync tasker runs the same service inline, following `patterns-trigger-dev.md`.

## R-7 Relay reliability and flood limit

- **Decision**: Relay is a separate task per message (`booking-replies.relay-message`) with `retry.maxAttempts: 3` and exponential backoff. The message is saved before the relay task is enqueued, so a relay failure never removes it (FR-039). Flood limit counts relayed messages for the booking since the start of the current UTC day (FR-021, Assumption "Flood limit overflow"). Messages over the limit are saved with `relayed = false`, and the host gets one notice that relaying is paused for that booking today.
- **Rationale**: Meets SC-002 (5 minutes, given three retries) and keeps messages out of the relay queue under flood.
- **Alternatives considered**: A rolling 24-hour window. Rejected: a calendar day is easier to explain on the admin page and matches the spec's wording "per day".

## R-8 Seat visibility rules

- **Decision**: `visibility.ts` is a pure function taking the viewer role, the event type's `seatsShowAttendees` flag (`packages/prisma/schema.prisma` line 229), and the booking's participants. Output: display name and address for each other participant, and the "In this conversation" line. When `seatsShowAttendees` is false, other seat attendees appear as "Another attendee" with no address. The host always sees full details. The same function is used by relay and by the Conversation view, so they cannot disagree (SC-005).
- **Rationale**: Resolves the central privacy conflict in the spec (FR-014).
- **REVIEW**: The spec calls this "the most significant decision in this spec". It should be confirmed at the design review.

## R-9 Spoofing risk for CANCEL (REVIEW)

- **Decision**: Sender matching uses the `From` address, as approved in the PRD (§2.2). CANCEL, CONFIRM and DECLINE are gated by role (FR-008) and recorded in the audit with the sender address (FR-018). No stronger check is added in this plan.
- **Rationale**: FR-035 forbids using authentication results to accept or reject, so a DMARC-based check for CANCEL would contradict an approved requirement.
- **Recommendation for review**: Before GA, decide whether CANCEL needs a second factor, for example a reply-to-confirm step, or a DMARC-pass requirement that overrides FR-035 for CANCEL only. Record the decision in the spec.

## R-10 Settings placement

- **Decision**: `User.allowBookingReplies` (Settings → General, default true). `EventType.allowBookingReplies` (Advanced tab, default true). Replies are accepted only when both are on (FR-027). When the host setting is off, emails carry no reply address (FR-028).
- **Rationale**: Matches the spec's stated placement.

## R-11 Admin page and feature flag

- **Decision**: Admin page at `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`, following the existing admin pages. Data comes from admin procedures in `packages/trpc/server/routers/viewer/admin/`. The `booking-replies` flag is seeded by migration, following `data-prisma-feature-flags.md`, with `enabled = false`.
- **Rationale**: Existing conventions. Permission check stays in `page.tsx`, never in `layout.tsx` (CLAUDE.md).

## R-12 Retention

- **Decision**: `InboundEmail` rows older than 30 days are deleted by a daily cron route in `apps/web/app/api/cron/booking-replies-retention/route.ts`, following the existing cron route pattern. Message bodies live on `BookingConversationMessage` and are not in the inbound log, so the inbound log holds headers and status only.
- **Rationale**: FR-034. Keeping bodies out of the inbound log avoids two retention rules.

## R-13 Logging

- **Decision**: Log only ids, provider, status, and error codes. Never log bodies, subjects, or addresses at info level. A test scans the captured log output for body text (SC-008).

## Open items carried forward

- Approval of the schema change (slice 1).
- Approval of the MIME parser and HTML converter (R-4).
- Design-review decisions R-8 and R-9.
