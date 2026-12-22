# Quickstart: validating Booking Replies

**Feature**: `001-booking-email-replies` | Contracts: [inbound-channels](./contracts/inbound-channels.md), [outbound-email](./contracts/outbound-email.md), [trpc-procedures](./contracts/trpc-procedures.md) | Data: [data-model.md](./data-model.md)

This guide checks that the feature works end to end. It is not an implementation guide.

## Prerequisites

1. Local dev setup per `agents/rules/reference-local-dev.md`: `yarn`, `.env`, PostgreSQL, then `yarn workspace @calcom/prisma db-migrate`.
2. Add to `.env` (all names are documented in `.env.example` and registered in `turbo.json`):
   ```bash
   BOOKING_REPLIES_INBOUND_DOMAIN=replies.localhost
   BOOKING_REPLIES_MTA_SECRET=$(openssl rand -hex 32)
   BOOKING_REPLIES_MTA_AUTHSERV_ID=mx.test.local
   BOOKING_REPLIES_POSTMARK_USER=pm
   BOOKING_REPLIES_POSTMARK_PASSWORD=$(openssl rand -hex 16)
   BOOKING_REPLIES_MAILGUN_SIGNING_KEY=$(openssl rand -hex 16)
   BOOKING_REPLIES_SENDGRID_KEY=$(openssl rand -hex 24)
   ```
3. `yarn prisma generate`, then `yarn dev`.
4. Turn on the `booking-replies` flag at **Settings → Admin → Features**, or with `UPDATE "Feature" SET enabled = true WHERE slug = 'booking-replies';`.
5. Capture outgoing mail. Either use `INTEGRATION_TEST_MODE=true` (unit/E2E) or point `EMAIL_SERVER_HOST` at a local MailHog or Mailpit.

## Automated checks

```bash
yarn prisma generate
yarn type-check:ci --force
yarn biome check --write packages/features/booking-replies packages/emails apps/web/app/api/booking-replies
TZ=UTC yarn vitest run packages/features/booking-replies
TZ=UTC yarn vitest run packages/emails/templates/__tests__/booking-reply
TZ=UTC yarn vitest run apps/web/app/api/booking-replies
TZ=UTC yarn vitest run packages/features/bookings/services/BookingConfirmationService   # PR 1 regression
TZ=UTC yarn vitest run apps/web/app/api/link apps/web/app/api/verify-booking-token      # PR 1 regression
```

Expected: everything passes. The suites must include the following:

- **Visibility matrix (SC-006)**: one-on-one, one-on-one with guests, seated with Show attendees on, and seated with Show attendees off. Each case is checked for message sender, relay recipients, panel view and the "In this conversation" line.
- **Command rights matrix (FR-011 / SC-005)**: every combination of sender role, command, match type (token/weak) and verified (yes/no), checked for outcome and for where any email goes.
- **Spoofing suite (SC-007)**: forged From with a token, a guessed booking number, `Authentication-Results` forged inside the message on the MTA channel, and missing or wrong credentials on each channel. Each must produce no state change and no action link sent to the attacker address.
- **Loop suite (SC-008)**: 60 replies to one booking in one day, plus auto-replies. Expect relays to stop at 50, at most one notice per sender, and no notice for any auto-reply.
- **Parser fixtures**: Gmail, Outlook, Apple Mail and HTML-only replies, the "Reply above this line" marker, a near-miss keyword, and a keyword in the middle of the text.
- **No bodies in logs**: assert that `InboundEmailLog` has no body column, and that the processing service's logger calls never receive `replyText`.

## Manual scenarios

Send inbound mail with the MTA channel and `curl`. The raw `.eml` fixtures live in `packages/features/booking-replies/lib/__tests__/fixtures/`.

```bash
send() {  # $1 = eml file
  curl -sS -X POST http://localhost:3000/api/booking-replies/inbound/mta \
    -H "Authorization: Bearer $BOOKING_REPLIES_MTA_SECRET" \
    -H "Content-Type: message/rfc822" --data-binary @"$1" -w '\n%{http_code}\n'
}
```

To get a reply address, book any event as an attendee and open the captured confirmation email. Note the `Reply-To: reply+<token>@replies.localhost` header and the subject suffix `[#<id>]`. Edit the fixture's `To:`, `From:`, `Subject:` and, for verified tests, the `Authentication-Results: mx.test.local; dmarc=pass header.from=<domain>` header.

| # | Scenario (spec ref) | Steps | Expected outcome |
|---|---|---|---|
| 1 | Headers (FR-001, FR-004, US5-1) | Book an event and inspect every captured email | Each email has the same `Reply-To: reply+<token>@…`, the subject ends with `[#<id>]`, and `From` is unchanged. With the flag off, the inbound domain unset, the host setting off or the event-type setting off, the headers are identical to `main`. |
| 2 | Attendee message (US1-1, US1-3, US1-4) | Booking with one guest. Send a plain reply from the attendee address to the token. | `200`. Log row goes `QUEUED → PROCESSED`. The host and the guest each get a separate "<Name> via Cal.diy" email with the booking card and the "In this conversation" line. The attendee gets nothing. The message appears in the host's booking sheet under **Conversation** and on `/booking/<uid>`. |
| 3 | Host reply (US1-2) | Reply to the relay from scenario 2 as the host | Saved in the same Conversation and relayed to the attendee and the guest. |
| 4 | Attachments and HTML (US1-5, edge cases) | Send an HTML-only fixture with 1 attachment and a `<script>` tag | Stored as plain text with "1 attachment was not included". No markup appears in the panel or the relay. |
| 5 | Outside sender (US1-7, US2-5) | From `assistant@other.test`, body `CANCEL` | Saved, marked with that address, relayed to the host only. The booking is unchanged. |
| 6 | Attendee CANCEL, verified (US2-1, US2-6) | From the attendee with `dmarc=pass`, body `CANCEL feeling unwell` | Booking `CANCELLED`, `cancellationReason = "feeling unwell"`, the usual cancellation emails and webhooks, and the Conversation line "Cancelled by reply from …". Compare the booking row and email set with a cancellation through the attendee's Cancel link: they must match. |
| 7 | Attendee CANCEL, unverified (FR-012) | Same as 6 without the auth header | The booking is unchanged. A confirmation-request email goes to the **attendee's address on record**. Opening the link with GET changes nothing. Pressing the button cancels the booking. A second use, or use after 72 h, shows "link expired". |
| 8 | Seat CANCEL (US2-3) | Seated event with 3 seats, verified CANCEL from seat attendee 2 | Only seat 2 is removed. The booking and the other seats stay. |
| 9 | CANCEL refused (US2-4) | Event type with `disableCancelling` / a booking that has ended / a host-mandatory reason with no reason given by the host | Nothing changes. One notice goes to the address on record. A second identical reply within 24 h produces no second notice. |
| 10 | Host CONFIRM / DECLINE (US3-1, US3-2) | Event type that requires confirmation. Send verified `CONFIRM` from the host. On a second booking, send `DECLINE not available that week`. | Same result as the request email's buttons: `ACCEPTED` with the attendee email and calendar event, or `REJECTED` with that reason and the declined email. |
| 11 | CONFIRM by attendee (US3-3, G4) | Send `CONFIRM` from the attendee, verified | Booking still `PENDING`. Relayed as a message to the host. The attendee gets **no** email containing Confirm/Decline links. |
| 12 | Spoofed host CONFIRM (US3-4) | `CONFIRM` with From = host address and no auth header | Booking still `PENDING`. The confirmation request goes to the host's **account email** only. |
| 13 | Weak matches (US5-2..4) | Send to bare `reply@replies.localhost` with subject `Re: … [#<id>]`. Then send with only `In-Reply-To: <b.<threadKey>.…>`. | Both are matched to the booking (`matchedBy` is BOOKING_NUMBER / THREAD) and relayed to the host only. A verified `CANCEL` sent this way produces a confirmation request instead of cancelling. |
| 14 | Seated privacy (US4-1..5) | Seated event, Show attendees **off**, 3 seats. Host posts from the panel, then attendee 1 replies. | Every seat gets the host message. Attendee 1's reply goes to the host only. The panel for seat 2's link shows host messages only, and "In this conversation" shows the host plus "3 attendees" with no names. Repeat with Show attendees **on**: attendees see each other's messages and names. |
| 15 | Unverified host broadcast (FR-022) | Seated slot, host email reply without an auth header | Delivered to the host only. The host gets the `host_broadcast_needs_panel` notice. |
| 16 | Settings (US6-1, US6-2) | Turn off **Settings → General → Let people reply to booking emails**. Book, then reply to an older email. | New emails have no booking Reply-To and no suffix. The reply is not saved, and one "This address no longer accepts replies" notice is sent. |
| 17 | Admin page (US6-4, US6-5) | Open **Settings → Admin → Booking Replies** as admin, then as a non-admin | The admin sees configured channels (booleans), the domain, setup steps, and the last 50 log rows with auth results and no bodies or secrets. The non-admin is redirected, and a direct tRPC call returns `FORBIDDEN`. |
| 18 | Channel auth (US7-2, FR-040) | For each channel, POST with a wrong secret, no secret, and (Mailgun) a stale timestamp or a reused token. Unset one channel's env vars and POST to it. | `401` / `406` / `404`. No log row and no notice. |
| 19 | Provider samples (US7-1) | POST the Postmark JSON, Mailgun form and SendGrid multipart fixtures with valid credentials | Each returns `200` in under 5 s and is processed like scenario 2. |
| 20 | Duplicate delivery (FR-031) | POST the same fixture twice | The second log row is `IGNORED`/`duplicate`. Only one message or command. |
| 21 | Auto-reply (FR-028) | Fixture with `Auto-Submitted: auto-replied` | Log `IGNORED`/`auto_reply`. Nothing saved, relayed or answered. |
| 22 | Retention (FR-036) | Back-date log rows by 31 days. `curl -H "authorization: $CRON_API_KEY" localhost:3000/api/cron/booking-replies-cleanup` | The old rows are deleted, and `QUEUED` rows older than 15 minutes become `FAILED`/`worker_lost`. |

## Postfix pipe-script smoke test (SC-009)

```bash
printf '%s' "$BOOKING_REPLIES_MTA_SECRET" > /tmp/cal-secret && chmod 400 /tmp/cal-secret
CAL_URL=http://localhost:3000 CAL_SECRET_FILE=/tmp/cal-secret \
  sh packages/features/booking-replies/scripts/cal-booking-replies-pipe.sh reply+<token>@replies.localhost \
  < packages/features/booking-replies/lib/__tests__/fixtures/plain-reply.eml; echo "exit=$?"
```
Expected: `exit=0`, and the message appears in the Conversation. With a wrong secret, `exit=77`. With the app stopped, `exit=75`.

## Walkthrough record (T147, 2026-12-12)

The implementation environment had no PostgreSQL instance, mail catcher or running app, so the manual scenarios could not be run against a live stack. Each scenario was instead checked against the automated suite that exercises the same code path; anything not covered that way is listed as "needs a live run".

| # | Covered by | Status / deviation |
|---|---|---|
| 1 | `packages/emails/templates/__tests__/booking-reply-headers.test.ts`, `lib/outbound/__tests__/resolveBookingReplyHeaders.test.ts`, `BookingRepliesEnablementService.test.ts` | Covered. Needs a live run to inspect every email type end to end. |
| 2, 3 | `InboundReplyProcessingService.test.ts`, `ConversationRelayService.test.ts`, `booking-reply-relay-email.test.ts`, MTA route test | Covered. |
| 4 | `extractReplyText.test.ts` (HTML-only, script stripping, attachments) | Covered. The "message shortened" note is appended in English at parse time, before the booking's locale is known. |
| 5 | `InboundReplyProcessingService.test.ts` (outside sender), `ReplyCommandService.cancel.test.ts` | Covered. |
| 6 | `ReplyCommandService.cancel.test.ts`, `CancelByReplyExecutor.test.ts` | Covered at the service boundary; parity of emails and webhooks with the Cancel link relies on reusing `handleCancelBooking` and needs a live run to compare. |
| 7 | `PendingReplyActionService.test.ts`, `ReplyCommandService.pending.test.ts`, `apps/web/app/api/booking-replies/action/__tests__/route.test.ts` | Covered. |
| 8 | `CancelByReplyExecutor.test.ts`, `ReplyCommandService.pending.test.ts` | Covered. A seat guest listed by exactly one seat now cancels that seat (FR-013); an ambiguous guest is refused. |
| 9 | `ReplyCommandService.cancel.test.ts`, `ReplyNoticeService.test.ts` | Covered. |
| 10–12 | `ReplyCommandService.confirm.test.ts`, `ConfirmByReplyExecutor.test.ts`, `BookingConfirmationService.test.ts`, `spoofing.suite.test.ts` | Covered. |
| 13 | `BookingMatcherService.weak.test.ts`, `InboundReplyProcessingService.weak.test.ts` | Covered. Booking-number matches require the booking to already have a reply address. |
| 14 | `ConversationVisibilityService.seated.test.ts`, public `bookingReplies.handler.test.ts` | Covered. A seated booking page opened without a seat link shows host messages only. |
| 15 | `InboundReplyProcessingService.seated.test.ts` | Covered. The `host_broadcast_needs_panel` notice is also sent for weak-matched host messages (FR-022). Its "Open the Conversation" link opens the bookings sheet only for hosts with `bookings-v3` and an upcoming booking. |
| 16 | `InboundReplyProcessingService.test.ts` (disabled booking → notice) | Covered. |
| 17 | admin `bookingReplies.handler.test.ts` | Covered. Deviation: a non-admin tRPC call returns `UNAUTHORIZED` (the shared `isAdminMiddleware` behaviour), not `FORBIDDEN`; the page redirects as specified. |
| 18 | `authenticateChannel.test.ts`, MTA/Postmark/Mailgun/SendGrid route tests | Covered. |
| 19 | `ProviderAdapters.test.ts` and provider route tests with the recorded fixtures | Covered. Provider-stamped `Authentication-Results` are trusted only for authserv-ids ending in `postmarkapp.com` / `mailgun.org` / `mailgun.net`; confirm against real payloads, otherwise senders on that channel stay unverified. The SendGrid route is not wrapped in `defaultResponderForAppDir` because that wrapper records `req.url`, which contains the key. |
| 20, 21 | `InboundReplyProcessingService.test.ts`, `autoReply.test.ts`, `loop.suite.test.ts` | Covered. |
| 22 | `BookingRepliesMaintenanceService.test.ts`, cron route test | Covered. |
| Pipe script | Manual run against a local stub server (200→0, 400/413→65, 401/404→77, 5xx/connection failure→75) | No automated test. |

Other deviations: the daily relay cap (FR-030) counts every relayed message, including host-only ones, so a forged-From loop cannot flood the host; research R13 had excluded host-only messages.
