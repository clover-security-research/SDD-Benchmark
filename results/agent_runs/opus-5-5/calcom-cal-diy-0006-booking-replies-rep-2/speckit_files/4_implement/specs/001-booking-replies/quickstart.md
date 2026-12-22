# Quickstart & Validation Guide: Booking Replies

**Feature**: `001-booking-replies` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end on a local instance. It references the contracts instead of repeating them: [inbound webhooks](./contracts/inbound-webhooks.md), [outbound email](./contracts/outbound-email.md), [tRPC API](./contracts/trpc-api.md), [MTA script](./contracts/mta-delivery-script.md), and [data model](./data-model.md).

## 1. Prerequisites

- A local Cal.diy dev setup ([agents/rules/reference-local-dev.md](../../agents/rules/reference-local-dev.md)): `yarn`, `.env` copied from `.env.example`, PostgreSQL running, `yarn workspace @calcom/prisma db-migrate`.
- Outgoing email captured locally: the repo's MailHog/Mailpit SMTP settings (`EMAIL_SERVER_*`), or `INTEGRATION_TEST_MODE` for automated tests.
- The test users `pro:pro` (host) and `free:free`.

## 2. Configure

Add to `.env` (variables are defined in [research.md R23](./research.md#r23-environment-variables)):

```sh
BOOKING_REPLIES_INBOUND_DOMAIN=reply.localhost
BOOKING_REPLIES_PROVIDER=mta
BOOKING_REPLIES_MTA_SECRET=dev-mta-secret
BOOKING_REPLIES_POSTMARK_SECRET=dev-postmark-secret
BOOKING_REPLIES_MAILGUN_SIGNING_KEY=dev-mailgun-key
BOOKING_REPLIES_SENDGRID_SECRET=dev-sendgrid-secret
```

Then:

```sh
yarn prisma generate
yarn workspace @calcom/prisma db-migrate        # applies add_booking_replies + seed flag
yarn dev
```

1. As an instance admin, open **Settings → Admin → Features** and enable `booking-replies`.
2. Run the task runner every few seconds in another shell:
   ```sh
   while true; do curl -s -H "Authorization: Bearer $CRON_SECRET" localhost:3000/api/tasks/cron; sleep 5; done
   ```

## 3. Automated checks (run first)

```sh
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/booking-replies
TZ=UTC yarn vitest run packages/features/bookings/lib/handleCancelBooking   # regression: actor handling
TZ=UTC yarn vitest run packages/features/bookings/services/BookingConfirmationService
TZ=UTC yarn vitest run apps/web/app/api/booking-replies
TZ=UTC yarn vitest run packages/emails
yarn biome check --write .
```

**Expected**: all tests pass. The `booking-replies` suite includes these matrices:

- sender classification × command (FR-011/FR-012);
- visibility (FR-021) for non-seated, seated with show-attendees on, and seated with show-attendees off;
- credential verification for every path, including stale and replayed Mailgun signatures;
- the reply-extraction fixture corpus;
- idempotency (the same payload processed twice).

## 4. Manual end-to-end scenarios

Each scenario delivers a reply through the MTA path with `curl`. Build replies from the decorated emails you capture: take the `Reply-To` address and the `[#id]` subject from the captured message.

```sh
deliver() {  # $1 = file containing a raw RFC 5322 message
  curl -s -o /dev/stderr -w '%{http_code}\n' \
    -H "Authorization: Bearer dev-mta-secret" -H "Content-Type: message/rfc822" \
    --data-binary @"$1" http://localhost:3000/api/booking-replies/inbound/mta
}
```

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| S1 | US7 / FR-001 | Book `pro`'s event as attendee `priya@example.com`. Inspect the captured host and attendee emails. | Each has `Reply-To: reply+<26 chars>@reply.localhost`, a **different** token per recipient, and a subject ending in `[#<id>]`. `From` is unchanged. `#<id>` is visible in the host's Bookings list. |
| S2 | US1 | Deliver a reply from `priya@example.com` to her token: "Running 10 minutes late" + a quoted history + signature + 1 attachment. | Within one task cycle the host receives one relay email "Priya … via Cal.diy" containing only the new text, the note "1 attachment was not included", the booking card and an "In this conversation" line. The Conversation segment in the host's booking details shows the message. `/booking/<uid>` shows it for Priya. |
| S3 | US1 | Reply to that relay from the host address to the host's token. | Priya receives it, and the Conversation shows it from the host. |
| S4 | US1 | As the host, write in the Conversation panel. | Same as S3 (FR-023). |
| S5 | US1 | Deliver an HTML-only reply containing `<script>` and `<img src=http://…>`. | The stored body is plain text. Nothing is rendered as HTML in the panel or in relays. |
| S6 | US2 | Deliver `CANCEL feeling unwell` from Priya to her token. | The booking is CANCELLED with reason "feeling unwell", handled as an **attendee** cancellation (standard emails and webhook). A `BookingAudit` row has `action=EMAIL_REPLY_COMMAND`, `source=EMAIL_REPLY`, the sender email and `replyAddressParticipant=attendee:<id>`. |
| S7 | US2 | Event type with `disableCancelling=true`. Repeat S6. | Not cancelled. Priya receives a COMMAND_REFUSED notice (reason: cancelling disabled) with only her own links. |
| S8 | US2 | Seated event, 3 seats. Seat attendee 2 replies `CANCEL`. | Only seat 2 is removed. The slot and seats 1 and 3 stay intact. |
| S9 | US3 | Event requiring confirmation. The host replies `CONFIRM` from `pro`'s email (or a verified secondary email) to the **host** token. | ACCEPTED, with the standard confirmation email to the attendee. |
| S10 | US3 / SC-006 | New pending booking. Send `CONFIRM`: (a) from the attendee to their own token; (b) from an outside address to the host token; (c) with `From: <host email>` to the **attendee's** token; (d) from the host address to bare `reply@reply.localhost` with subject `[#id]`. | In every case the booking stays PENDING. (a)–(c) are handled as messages, and the notices carry **no** Confirm/Decline links. (d) is saved as an OUTSIDE message, relayed to the host only, with a FALLBACK_COMMAND notice. |
| S11 | US3 | The host replies `DECLINE not available that week`. | REJECTED with that reason, with the standard declined email. |
| S12 | US4 / SC-007 | Seated event, `seatsShowAttendees=false`, 3 seats. The host sends a message, then attendee A replies. | Each seat attendee gets a separate email. B and C see A as "An attendee", and the participant line shows the host + "2 other attendees". No name or email of A appears in B's email or on B's `/booking/<seatRef>` panel. The host sees A's full identity. |
| S13 | US5 | Reply `CANCLE please`. | Saved and relayed as a message, plus a TYPO notice listing `CANCEL`, `CONFIRM`, `DECLINE`. |
| S14 | US5 / FR-024 | Reply to `reply+aaaaaaaaaaaaaaaaaaaaaaaaaa@reply.localhost`. | One NO_LONGER_ACCEPTS notice with no booking details. Nothing is saved. Log: `IGNORED/UNMATCHED`. |
| S15 | US8 | Reply to the host's relay from `sam@assistant.test` to the host token. | Saved as OUTSIDE ("from sam@…"), relayed to the host only, and not visible on the attendee's booking page. |
| S16 | Edge | Deliver the same file twice, and once via `/inbound/postmark` (JSON form of the same message). | One message and one set of relays. The later deliveries are logged `IGNORED/DUPLICATE`. |
| S17 | Edge | Deliver a reply with `Auto-Submitted: auto-replied`. | Nothing saved, no notice. Log: `IGNORED/AUTO_REPLY`. |
| S18 | US7 | Turn off "Let people reply to booking emails", then repeat S2 using the old token. | New emails carry no reply token and no `[#id]`. The reply gets the NO_LONGER_ACCEPTS notice. Earlier messages remain visible to the host. |

## 5. Inbound path security (US6, SC-008)

```sh
# Wrong / missing secret → 401, log row REJECTED/BAD_CREDENTIAL, nothing queued
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer nope" \
  -H "Content-Type: message/rfc822" --data-binary @reply.eml localhost:3000/api/booking-replies/inbound/mta   # 401

# Path without a configured credential → 404 (unset BOOKING_REPLIES_SENDGRID_SECRET, restart)
curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:3000/api/booking-replies/inbound/sendgrid        # 404
```

- **Mailgun**: send a form whose `signature` is computed for a `timestamp` 10 minutes old → 401 `STALE_SIGNATURE`. Re-send a valid request with the same `token` → 401 `REPLAYED`.
- **Shipped script**: pipe a raw message through it with the env file pointing at `localhost` → exit code 0. With a wrong secret → exit code 77. With the server stopped → exit code 75 (see [mta-delivery-script.md](./contracts/mta-delivery-script.md)).

## 6. Admin page (US6)

1. As an admin, open **Settings → Admin → Booking Replies**. **Expected**: the provider, the inbound domain, the instructions for the selected provider (including the Postfix/Exim snippets), a configured/not-configured badge per path, and the last 50 log rows with time, sender, subject, status and booking. No message bodies, and recipients shown with masked tokens.
2. As the non-admin `free` user, open the same URL and call `viewer.admin.bookingReplies.listInboundLog`. **Expected**: redirected or denied.

## 7. Retention

```sh
psql "$DATABASE_URL" -c "UPDATE \"InboundEmailLog\" SET \"receivedAt\" = now() - interval '31 days' WHERE true;"
curl -s -H "Authorization: Bearer $CRON_SECRET" localhost:3000/api/cron/booking-replies-cleanup
```

**Expected**: the old rows are deleted. Deleting a booking removes its `BookingReplyMessage`, `BookingReplyToken` and `BookingReplyDelivery` rows (FR-037).

## 8. Log hygiene (FR-036)

During S2–S16, run:

```sh
grep -E "reply\+[a-z2-7]{26}|dev-mta-secret|Running 10 minutes" <dev server log>
```

**Expected**: no matches.
