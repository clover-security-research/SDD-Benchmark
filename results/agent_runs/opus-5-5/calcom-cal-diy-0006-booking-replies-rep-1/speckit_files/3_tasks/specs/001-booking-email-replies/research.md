# Phase 0 Research: Booking Replies — just hit Reply

**Feature**: `001-booking-email-replies` | **Date**: 2026-12-12 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

Nobody was available to answer questions during planning. Every open point below was decided here, using the existing code as evidence. Each entry gives the **Decision**, the **Rationale** and the **Alternatives considered**.

---

## R1. Where the reply address and the `[#n]` subject suffix are added to outgoing email

**Decision**: Add them once, in `BaseEmail.sendEmail()` (`packages/emails/templates/_base-email.ts`).
- A new overridable hook, `protected getBookingReplyContext(): CalendarEvent | null`, returns `null` by default.
  - `OrganizerScheduledEmail` and `AttendeeScheduledEmail` override it to return `this.calEvent`. Together these two cover ~20 subclasses, including request, cancelled, rescheduled, declined, location-change, add-guests, seat, reassigned and request-reminder emails.
- After `getNodeMailerPayload()`, `sendEmail()` calls `resolveBookingReplyHeaders(calEvent)` from `@calcom/features/booking-replies/lib/outbound/resolveBookingReplyHeaders`. That function:
  - returns `null` when Booking Replies is not enabled for the booking (FR-034);
  - otherwise returns `{ replyTo, subjectSuffix, messageId }`, creating the reply address if it doesn't exist yet (FR-003).
- When enabled:
  - `replyTo` is **replaced** with the booking reply address alone;
  - ` [#<booking.id>]` is appended to the subject unless it is already present;
  - a `Message-ID` is set (see R6).
- The same step must also run in the `INTEGRATION_TEST_MODE` branch, which currently returns before the subject is decoded. Otherwise unit and E2E tests won't see the headers.

**Rationale**:
- `getReplyToHeader` / `getReplyToEmail` are used in ~22 templates, but they only control Reply-To, and subjects are built in ~20 separate places. `sendEmail()` is the only point that every booking email passes through.
- `packages/emails` already imports from `@calcom/features` (`FeaturesRepository`, `eventNaming`), so this adds no new edge to the dependency graph.
- Replacing Reply-To, rather than appending to it, matters. Today the attendee Reply-To lists the other attendees and the organizer. With Booking Replies on, "Reply all" would otherwise skip the Conversation and, on seated events, leak addresses (G5).

**Alternatives considered**:
- Editing every template's `getNodeMailerPayload`: about 25 files, and easy to miss future templates.
- Changing only `getReplyToHeader`: doesn't cover subjects or Message-ID.
- Adding the data to `CalendarEvent` at every builder site (`CalendarEventBuilder`, `handleCancelBooking`, the confirm handler, the seat handlers): too many call sites, and bookings created before the feature would be missed.

## R2. What the "booking number" is

**Decision**: The booking number is `Booking.id`, rendered as `[#48213]`, which matches the spec example.
- The spec says hosts "already see" this number, but the code shows they currently see only the booking **UID** (the bookings list filter column and the CSV export).
- So the plan adds a small "Booking #48213" line to the header of the host's booking details sheet. That makes the subject suffix recognisable and lets hosts quote it.

**Rationale**:
- The UID is 22+ characters, too long for a subject tag.
- The spec already treats the booking number as guessable, which is why it is only a **weak** match (FR-005, FR-020).
- `/api/cancel` refusing integer IDs is consistent with this: the number never authorises anything by itself.

**Alternatives considered**:
- A new short public number per booking: needs a migration of the large `Booking` table and adds nothing in security, since the match is weak anyway.
- The UID: too long, and it's a bearer secret for the booking page, so it doesn't belong in subjects.

## R3. Reply token format and storage

**Decision**:
- New table `BookingReplyAddress`: `bookingId` is unique, plus a `token` and a `threadKey`. Rows are created lazily on the first send through an upsert keyed on `bookingId`, which covers FR-003.
- `token`: 20 lowercase RFC 4648 base32 characters from `crypto.randomBytes`. That's 100 bits, above the 80-bit minimum.
- Address: `reply+<token>@<BOOKING_REPLIES_INBOUND_DOMAIN>`.
- The bare address `reply@<domain>` is the fallback target for mangled replies (US5).
- A seated slot is a single `Booking` row with several `BookingSeat`s, so "one address per slot" (FR-002) holds without extra work.

**Rationale**: A separate table avoids a migration on `Booking` and keeps tokens out of every `Booking` select. A unique index gives O(1) lookup.

**Alternatives considered**:
- A column on `Booking`: wide-table migration, and it would be included in every `select *`-style path.
- A token derived by HMAC over the booking id: can't be rotated or revoked per booking, and a leaked key compromises every booking.

## R4. Inbound channel endpoints and authentication

**Decision**: There are four App Router routes under `apps/web/app/api/booking-replies/inbound/`. Each is a thin adapter: authenticate → normalise into `InboundEmail` → write the log row → dispatch → `200`. Details are in [contracts/inbound-channels.md](./contracts/inbound-channels.md).

| Channel | Route | Auth | Env |
|---|---|---|---|
| Postmark | `POST /api/booking-replies/inbound/postmark` | HTTP Basic | `BOOKING_REPLIES_POSTMARK_USER`, `BOOKING_REPLIES_POSTMARK_PASSWORD` |
| Mailgun | `POST /api/booking-replies/inbound/mailgun` | HMAC-SHA256(`timestamp`+`token`) with the signing key; timestamp no older than 5 min; `token` single-use | `BOOKING_REPLIES_MAILGUN_SIGNING_KEY` |
| SendGrid Inbound Parse | `POST /api/booking-replies/inbound/sendgrid/[key]` | secret path segment | `BOOKING_REPLIES_SENDGRID_KEY` |
| Own mail server | `POST /api/booking-replies/inbound/mta` | `Authorization: Bearer <secret>` sent by the pipe script | `BOOKING_REPLIES_MTA_SECRET`, `BOOKING_REPLIES_MTA_AUTHSERV_ID` |

- Every comparison uses a new shared helper, `safeCompare(a, b)` in `packages/lib/crypto/safeCompare.ts`. It wraps `crypto.timingSafeEqual` around SHA-256 digests of both inputs, so inputs of different lengths don't leak length or throw.
  - The existing call sites do the length check by hand (btcpayserver, decodeOAuthState). There's no shared helper today, and existing routes such as `webhook/app-credential` use `!==`.
- A channel whose env vars aren't set returns `404` and does no work (FR-040). Several channels can be active at the same time.
- Mailgun replay protection: a unique `providerNonce` column on `InboundEmailLog` holds `mailgun:<token>`. A duplicate insert means a replay, so the request is rejected with `401`. Rows live 30 days, which is far longer than the 5-minute timestamp window.

**Rationale**: Each provider has its own authentication model. Using separate routes keeps each adapter small and testable, and lets operators run two providers in parallel while migrating (US7-4).

**Alternatives considered**:
- One route with a `?provider=` parameter: mixes auth models, and a misconfiguration could open one channel through another.
- The PRD's unauthenticated raw channel: rejected by the spec (Assumption: own-mail-server shared secret).
- Redis for Mailgun nonces: `@upstash/redis` is optional on self-hosted instances. The database is always present.

## R5. Sender verification (FR-008, FR-041)

**Decision**: Each adapter turns the provider's authentication data into a normalised `AuthResults`:
```
{ dmarc?: "pass"|"fail"|"none"|..., spf?: {result, domain}, dkim?: [{result, domain}], raw: string }
```
`verified` is true when DMARC passed, or when SPF or DKIM passed **and** the domain is aligned with the From domain. Aligned means the same domain, or one is a subdomain of the other (relaxed alignment, without a public-suffix lookup).

Sources per channel:
- **Postmark**: the `Authentication-Results` / `Received-SPF` entries in the JSON `Headers` array that Postmark's own MX adds. Only the first (topmost) `Authentication-Results` header is used.
- **Mailgun**: the `X-Mailgun-Spf` and `X-Mailgun-Dkim-Check-Result` form fields, plus the topmost `Authentication-Results` in `message-headers`.
- **SendGrid**: the `SPF` and `dkim` form fields (for example `{@example.com : pass}`).
- **Own mail server**: only `Authentication-Results` headers whose authserv-id equals `BOOKING_REPLIES_MTA_AUTHSERV_ID` (FR-041). If that variable isn't set, every sender on this channel is unverified.

**Rationale**:
- The spec requires that a failed check never drops a reply. Verification only decides between *direct execution* and *a confirmation sent to the address on record*.
- If a provider gives incomplete data, the result is "unverified", which is the safe direction.
- Relaxed alignment without a public-suffix list can only produce false "unverified" results, never false "verified" ones. A subdomain relationship can't cross registrable domains, except under shared public suffixes. For those, DMARC from the receiving MX is the primary signal.

**Alternatives considered**:
- Doing our own DKIM/SPF validation (for example `mailauth`): new dependency, DNS lookups in the processing path, and the receiving MX already did this work.
- Adding the `psl` package: not worth a new dependency, given the safe failure direction.

**Implementation-time verification**: The exact header and field names for each provider are confirmed against each provider's current inbound documentation and recorded sample payloads, which become test fixtures. If a provider exposes no DKIM or DMARC data, its senders are only ever unverified, and commands from them go through the confirmation flow.

## R6. Thread reference matching (FR-005 step 3)

**Decision**: When enabled, outgoing booking emails get `Message-ID: <b.<threadKey>.<nanoid>@<inbound domain>>`.
- `threadKey` is a second random value (16 base32 characters) stored on `BookingReplyAddress`.
- On inbound mail, the `In-Reply-To` and `References` headers are scanned for `b.<threadKey>.` under our domain, and the key is looked up.

**Rationale**:
- No table of sent Message-IDs is needed; the code sets no Message-ID today.
- `threadKey` is separate from `token`, so a thread reference never works as a token. That keeps matches through it weak, as FR-005 requires.

**Alternatives considered**:
- Logging every sent Message-ID: a write on every outgoing email, plus a retention policy.
- Reusing `token` in the Message-ID: would make a thread match as strong as a token match, which the spec forbids.

## R7. Parsing a reply (MIME, quote and signature stripping, HTML, auto-replies)

**Decision**:
- **MIME** (own mail server channel only): add **`postal-mime`** (MIT, no dependencies, runs on Node) to `packages/features`. Postmark, Mailgun and SendGrid already deliver parsed fields.
- **Quote and signature stripping**: add **`email-reply-parser`** (MIT, a port of GitHub's library), wrapped in `extractReplyText()`. Extra rules on top:
  - cut at our own `--- Reply above this line ---` marker, which is added to the text and HTML of relayed emails;
  - cut at localized "On … wrote:" lines, in case the library misses them.
- **HTML-only replies**: use `sanitize-html` with `allowedTags: []`, after turning block elements into newlines. The package is already in the lockfile through `apps/web`; it gets added to `packages/features/package.json`.
- **Auto-reply detection**: `Auto-Submitted` other than `no`, `X-Autoreply`, `X-Autorespond`, `Precedence: bulk|junk|list`, `List-Id`, `X-Auto-Response-Suppress: All/OOF`, a null or `MAILER-DAEMON`/`postmaster` envelope sender, and `multipart/report` (DSN) content types.
- **Body cap**: 10,000 characters, then append `t("booking_reply_message_truncated")`.
- **Attachments**: counted from the provider's attachment fields or the MIME parts, and never stored or forwarded.

**Rationale**:
- The repo has no inbound parser (no mailparser, postal-mime or email-reply-parser), and hand-writing MIME parsing is risky.
- `postal-mime` is smaller than `mailparser` and needs no native modules.
- Under "Ask first: adding new dependencies" in `CLAUDE.md`, two small MIT dependencies are the minimum. Nobody was available to ask, so this decision is recorded here and flagged in the PR description for reviewers.

**Alternatives considered**:
- `mailparser`: heavier and pulls in iconv-lite and similar.
- Mailgun's `stripped-text`: only one provider has it, and results would differ between channels.
- `turndown`: produces Markdown, not plain text.

## R8. Command parsing

**Decision**: `parseCommand(text)`:
1. Take the first non-empty line and split it on whitespace.
2. If the first word, upper-cased and with trailing `:`/`.`/`!` removed, is one of `CANCEL`, `CONFIRM` or `DECLINE`, the reply is a command. For CANCEL and DECLINE, the rest of that first line (trimmed) is the reason.
3. Otherwise it's a message. A **near miss** (Damerau-Levenshtein distance ≤ 2 from a keyword, first word 4–9 characters, for example `CANCLE`) sets `nearMissKeyword`, which triggers the FR-027 notice.
4. CONFIRM ignores any trailing text.

**Rationale**: This follows FR-010 and the "Keyword in the middle" and "Misspelt keyword" edge cases. A small pure function is easy to test exhaustively.

## R9. Running commands with the existing behaviour (FR-013–FR-016)

**Decision**:
- **CANCEL**: call `handleCancelBooking` from `packages/features/bookings/lib/handleCancelBooking.ts`. It is already in `features` and already used outside tRPC by `/api/cancel`.
  - Attendee, guest or seat attendee: `{ uid, cancellationReason, cancelledBy: <attendee record email>, seatReferenceUid: <their seat's referenceUid, if seated> }` with `userId` unset. This is exactly what that person's Cancel link and `/api/cancel` produce for an anonymous user, including the `isCancellationUserHost === false` path, the reason requirement, the ended-booking check, `disableCancelling`, and refund/no-show fee handling.
  - Host: `{ uid, cancellationReason, cancelledBy: <host account email> }` with `userId: booking.userId` (host path, cancels the whole seated slot).
  - `allRemainingBookings` is never set, so only the emailed occurrence is cancelled.
  - The thrown `HttpError` messages are mapped to notice reasons.
- **CONFIRM/DECLINE**: preparatory refactor in **PR 1**. Move the body of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `packages/features/bookings/services/BookingConfirmationService.ts`, throwing `ErrorWithCode` instead of `TRPCError`.
  - `confirmHandler`, `/api/link` and `/api/verify-booking-token` become thin wrappers around it. Behaviour doesn't change; the existing tests cover this.
  - Booking Replies calls `confirm({ bookingId, confirmed, reason, recurringEventId: booking.recurringEventId, actor: <host user> })`, the same input the email buttons send.
- **Audit**:
  - Add `EMAIL_REPLY` to the `BookingAuditSource` enum and to `ActionSourceSchema` / `ValidActionSourceSchema`.
  - Pass `actionSource: "EMAIL_REPLY"` and the actor. `handleCancelBooking` and `bookingConfirmPatchBodySchema` already accept `actionSource`/`actor` but ignore them.
  - Booking Replies itself calls `getBookingAuditProducerService().queueCancelledAudit / queueAcceptedAudit / queueRejectedAudit` with `source: "EMAIL_REPLY"`, `actor` = `makeUserActor(host.uuid)` / `makeAttendeeActor(attendeeId)` / `makeGuestActor({email})`, and `context` extended with `emailReply: { senderEmail, role, verified, matchedBy, outcome }`.

**Rationale**:
- `packages/features` must not import `@calcom/trpc` (architecture rules), and the processing task runs in `features`.
- The confirm handler already has a TODO to turn it into a service.
- Reusing both entry points satisfies FR-016 by construction.

**Alternatives considered**:
- Injecting a "confirm executor" callback from `apps/web` into the task: background tasks don't run in a request, and Trigger.dev workers load from `packages/features`.
- Calling `handleConfirmation` directly: it skips the reject path, the payment-pending branch and the recurring handling.

## R10. Booking history entry (FR-017), given the audit pipeline's limits

**Finding**: `BookingAuditTaskerProducerService` skips writes when `organizationId === null` or the `booking-audit` flag is off. Most self-hosted bookings have no organization. The host sheet's "history" segment is also empty ("Booking history removed (enterprise)").

**Decision**: There are two records, and the first is authoritative:
1. **Authoritative, always written**: every command, whether executed, refused or sent for confirmation, creates a `BookingReplyMessage` row with `kind = COMMAND` and its `commandResult`. The Conversation panel renders it as a system line, for example "Cancelled by reply from j.kowalski@…", "Confirmation requested from host", or "CANCEL refused: cancellations are disabled". The panel is visible to the host and, for the sender's own commands, on the sender's booking page. This is the "booking history" for this feature.
2. **Additionally**: a `BookingAudit` row is queued with source `EMAIL_REPLY` and the `emailReply` context. It is written wherever the audit system is active (organizations with `booking-audit` on).

**Rationale**: This meets FR-017 on every instance without changing how the audit system is gated, which would be a separate cross-team decision.

**Alternatives considered**: Removing the org gate in the audit producer: out of scope, it affects every audit action, and the viewer UI is absent.

## R11. Background processing and retries (FR-038)

**Decision**: Use the current Tasker pattern (`packages/lib/tasker/Tasker.ts`), following `packages/features/calendars/lib/tasker/`:
- `BookingRepliesTasker`: `processInboundEmail(payload)`.
- `BookingRepliesTriggerTasker`: Trigger.dev `schemaTask` `booking-replies.process-inbound-email`, on queue `booking-replies` (concurrency 10), with retry `{ maxAttempts: 4, factor: 2, minTimeoutInMs: 5000, maxTimeoutInMs: 60000, randomize: true, outOfMemory: { machine: "medium-1x" } }`. That's the first run plus 3 retries with growing backoff.
- `BookingRepliesSyncTasker`: used when the async tasker isn't configured (most self-hosted instances). The route calls it inside Next's `after()`, so the HTTP response returns immediately. It retries in-process up to 3 times with growing backoff (2 s, 8 s, 30 s).
- When processing finally fails, the log is set to `failed` with the error.
- A `queued` log older than 15 minutes is swept to `failed` ("worker lost") by the cleanup cron.
- The route only authenticates, parses (with a size cap: the raw body is limited to 10 MB), writes the log row and dispatches. That keeps it well under 5 s.
- The task payload is the **normalised, already-stripped** `InboundEmail`: reply text ≤ 10,000 characters, attachment *count* only, no raw MIME. Message bodies are never stored in our database except as the saved Conversation message (FR-036).

**Rationale**:
- The legacy DB `Task` queue would persist bodies indefinitely: its `cleanup()` is commented out.
- The new Tasker is the documented pattern (`agents/rules/patterns-trigger-dev.md`) and already provides async-or-sync dispatch.

**Alternatives considered**:
- Legacy `tasker.create(...)` with a cron: bodies would be kept forever, and retries use a fixed interval.
- Processing synchronously in the route: risks the 5 s ack and provider retries.

## R12. Idempotency and races (FR-031, "two CANCEL replies together")

**Decision**:
- `InboundEmailLog.messageIdHash` stores the SHA-256 of the normalised `Message-ID`. Before processing, the service checks for an earlier log with the same hash in status `processed` or `ignored`. If one exists, the new log becomes `ignored (duplicate)`.
- The final guard is `BookingReplyMessage.inboundMessageIdHash @unique`. The message row is inserted **before** any command runs. A unique violation means a parallel worker took it, so processing stops.
- If there is no `Message-ID`, the hash is taken over `from|to|subject|date|first 1 KB of text`.
- Two different CANCEL emails are both inserted. The second one hits `handleCancelBooking`'s "This booking has already been cancelled" path and becomes notice reason `already_cancelled`.

## R13. Notice throttling (FR-029) and the daily relay cap (FR-030)

**Decision**:
- **Notices**: new table `BookingReplyNoticeThrottle`, keyed on `(scopeKey, recipientEmailHash)` with `lastSentAt`. `scopeKey` is `booking:<id>` or `token:<sha256(token)>`. Before sending, an atomic `INSERT … ON CONFLICT DO UPDATE SET lastSentAt = now() WHERE lastSentAt < now() - interval '24 hours' RETURNING 1` runs through `$executeRaw` in the repository. No row returned means the notice is suppressed. Auto-replies never reach this step.
- **Relay cap**: count `BookingReplyMessage` rows where `bookingId = ?`, `relayedAt` falls on today's UTC date, and the message wasn't host-only. That uses the index `(bookingId, createdAt)`. At ≥ 50, the message is saved, `relayStatus = SKIPPED_DAILY_LIMIT`, and the log records it.

**Rationale**:
- `checkRateLimitAndThrowError` (Unkey) allows everything when `UNKEY_ROOT_KEY` isn't set, as on most self-hosted instances. These limits are security controls (anti-backscatter), so they must hold everywhere.

## R14. Visibility (FR-021, FR-024, FR-026)

**Decision**: A single pure service, `ConversationVisibilityService`, decides both who gets a relay and who sees a message. Both the relay fan-out and the panel queries use it:
- **Inputs**: the booking participants (organizer, attendees with `bookingSeat`, guests), `eventType.seatsPerTimeSlot`, `eventType.seatsShowAttendees`, the message (sender role, `attendeeId`, `bookingSeatId`, `hostOnly`) and the viewer.
- **Guests in seated events**: guests are stored as extra `Attendee` rows sharing the seat's booking. The "seat group" of an attendee is the seat they belong to. Guests added through a seat booking have no own `BookingSeat`; they are linked by `BookingSeat.data.responses.guests`. If a guest can't be tied to a seat, it is treated as its own seat, which is the restrictive direction.
- **Rules** (implementing FR-020–FR-022):
  - Host messages go to everyone.
  - Messages from outside addresses or weak matches are host-only.
  - Seated with "Show attendees" off: attendee messages are host-only, and an attendee's panel shows host messages plus their own seat's messages.
  - Otherwise (non-seated, or seated with "Show attendees" on): everyone except the sender.
- **"In this conversation"**: when "Show attendees" is off, it shows the host plus `t("booking_reply_attendee_count", {count})`; otherwise it lists names and emails. The viewer sees no more than `handleSeatsEventTypeOnBooking` already shows them.

**Rationale**: One function, tested with a matrix (SC-006), avoids drift between relays and the panel.

## R15. One-click confirmation for unverified or weak commands (FR-012)

**Decision**:
- New table `PendingReplyAction`: `tokenHash` (SHA-256 of a 32-byte random token), `bookingId`, `action`, `reason`, `role`, `attendeeId?`, `recipientEmail` (the address on record), `expiresAt` (= now + 72 h), `usedAt`.
- The email goes **only** to the address on record: `booking.user.email` for host actions, or the attendee record's email.
- The link `GET /booking-replies/action/<token>` opens a confirmation page (`apps/web/app/(booking-page-wrapper)/booking-replies/action/[token]/page.tsx`) with one button. That button POSTs to `POST /api/booking-replies/action` with the token and a CSRF token. A GET request never changes state, so email link scanners that prefetch links can't trigger the action.
- On POST, a conditional update (`WHERE usedAt IS NULL AND expiresAt > now()`) marks the action used, then runs the same command executor as R9.

**Rationale**: Single use and expiry are enforced in the database. Mail scanners commonly prefetch links, which is why the existing `verify-booking-token` route already requires POST for rejections.

## R16. Settings and enablement (FR-032–FR-034)

**Decision**:
- `User.bookingRepliesEnabled Boolean @default(true)`. It's a real column, following the `receiveMonthlyDigestEmail` / `requiresBookerEmailVerification` pattern. It flows through `updateProfile.schema.ts`, the `me/get.handler.ts` return value, `UserRepository` selects, and a `SettingsToggle` in `general-view.tsx`.
- `EventType.bookingRepliesEnabled Boolean @default(true)`. It flows through the form types, `useEventTypeForm` defaults, `eventTypes/types.ts` update zod, the repository and lib selects, `defaultEvents.ts`, and `allManagedEventTypeProps`. The toggle sits in `EventAdvancedTab.tsx` and shows a hint when the host setting is off.
- New operational feature flag `booking-replies`: added to `AppFlags` and to `useFlags.ts` `initialData`, and seeded off by a migration.
- `BookingRepliesEnablementService.isEnabledForBooking(booking)` = `BOOKING_REPLIES_INBOUND_DOMAIN` is set ∧ the flag is enabled globally ∧ `user.bookingRepliesEnabled` ∧ (`eventType?.bookingRepliesEnabled ?? true`).
  - Bookings with no event type, such as dynamic group bookings, follow the host setting.
  - Flag lookups are memoised per process for 60 s, so an email burst doesn't hit the DB for every email.

## R17. Admin page (FR-035) and retention (FR-036)

**Decision**:
- **Page**: `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`, with the view in `apps/web/modules/settings/admin/booking-replies-view.tsx`.
  - Nav entry in `SettingsLayoutAppDirClient.tsx`. Access is guarded by the admin layout's role check and by `authedAdminProcedure`.
  - Router: `viewer.admin.bookingReplies.{getConfig, listInboundLog}` (last 50, newest first).
  - `getConfig` reports which channels are configured (booleans only, **never secrets**), the inbound domain, the MTA authserv-id, the inbound URLs, and the pipe-script instructions.
- **Retention**: new cron route `apps/web/app/api/cron/booking-replies-cleanup/route.ts`, secured like `calendar-subscriptions-cleanup` and scheduled daily in `apps/web/vercel.json`. Self-hosters use the same `CRON_API_KEY` curl pattern. It deletes:
  - `InboundEmailLog` older than 30 days;
  - expired or used `PendingReplyAction` older than 30 days;
  - `BookingReplyNoticeThrottle` older than 30 days.
  It also sweeps stale `queued` logs (R11).
- The spec's "existing cleanup job" is the cron-route pattern. The legacy `/api/tasks/cleanup` is a no-op.
- Application logs: the services log ids, statuses and hashes only. Body text is passed around as `bodyText` and never given to the logger. A unit test asserts this for the processing service's log calls.

## R18. Pipe script for the own mail server (FR-037, US7-3)

**Decision**: Ship `packages/features/booking-replies/scripts/cal-booking-replies-pipe.sh`, a POSIX `sh` script that needs `curl`.
- It reads the raw message from stdin and POSTs it as `Content-Type: message/rfc822` to `$CAL_URL/api/booking-replies/inbound/mta`, with `Authorization: Bearer $(cat $CAL_SECRET_FILE)`.
- It exits `75` (EX_TEMPFAIL) on any non-2xx response or network error, so Postfix retries.
- The admin page shows the script, a Postfix `master.cf`/`transport` example, and how to rotate the secret: set the new value on both sides and restart.
- The secret is read from a file, not passed as an argument, so it doesn't show up in `ps`.

## R19. Relay email

**Decision**:
- New class `BookingReplyRelayEmail extends BaseEmail` (`packages/emails/templates/booking-reply-relay-email.ts`), with a React template `BookingReplyRelayEmail.tsx`.
  - It reuses the `BaseScheduledEmail` pieces (`WhenInfo`, `LocationInfo`, `ManageLink`) to build the booking card with the **recipient's own** links: the `ManageLink` attendee variant, or the organizer variant for the host.
  - The template includes the "Reply above this line" marker, the "In this conversation" line, and a "sender not verified" badge when the sender is unverified.
- `from`: `"<sanitized name> via Cal.diy" <EMAIL_FROM>`.
  - The display name is cleaned by `sanitizeRelayDisplayName`: strip CR/LF and control characters, quotes, `<>`, and `@`; collapse whitespace; remove any "via Cal.diy" or "via <APP_NAME>" (case-insensitive); fall back to the local part of the address; limit to 64 characters.
  - The existing `sanitizeDisplayName` in `BaseEmail` is still applied afterwards.
- The relay email overrides `getBookingReplyContext()`, so it automatically gets the booking reply address and the `[#n]` suffix (FR-023).
- Message text is rendered as escaped plain text (React escapes it; newlines become `<br/>`). It never contains HTML.

## R20. Notices (FR-006, FR-027)

**Decision**:
- New class `BookingReplyNoticeEmail extends BaseEmail` with reasons: `no_longer_accepts_replies`, `cancel_not_allowed`, `booking_ended`, `reason_required`, `already_cancelled`, `already_confirmed`, `already_declined`, `not_pending`, `near_miss_keyword`, `host_broadcast_needs_panel`.
- Confirm/Decline buttons, using the existing `OrganizerRequestEmailV2` token links, are included **only** when all of these hold: the recipient is the host's account email, the booking is still `PENDING`, and the reason is one of the confirm-related reasons.
- The "no longer accepts replies" notice has no reply address and no booking card.
