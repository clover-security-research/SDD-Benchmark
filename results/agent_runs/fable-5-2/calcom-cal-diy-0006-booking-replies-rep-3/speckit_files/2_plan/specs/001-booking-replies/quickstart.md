# Quickstart: validating Booking Replies

How to check, on a development machine, that the feature works end to end. For the rules being checked see [contracts/](./contracts/); for the tables see [data-model.md](./data-model.md).

## Prerequisites

- The repository set up as in `agents/rules/reference-local-dev.md` (`yarn`, `.env`, database migrated, `yarn dx` or `yarn dev` running on `http://localhost:3000`).
- The seeded users `pro` (host) and `free`.
- An SMTP catcher for outgoing mail (the repository's dev setup uses MailHog on `localhost:8025`).

## Setup

1. Add to `.env` and restart:

   ```bash
   BOOKING_REPLIES_DOMAIN=replies.localhost.test
   BOOKING_REPLIES_SMTP_SECRET=$(openssl rand -hex 32)
   BOOKING_REPLIES_SMTP_AUTHSERV_ID=mx.localhost.test
   BOOKING_REPLIES_SENDGRID_SECRET=$(openssl rand -hex 32)
   CRON_SECRET=$(openssl rand -hex 16)
   ```

2. Apply the schema: `yarn workspace @calcom/prisma db-migrate` then `yarn prisma generate`.
3. Sign in as an admin, open Settings → Admin → Flags, switch on `booking-replies`.
4. In a second terminal, run the tasker every few seconds (stands in for the one-minute cron):

   ```bash
   while true; do curl -s -H "Authorization: Bearer $CRON_SECRET" localhost:3000/api/tasks/cron >/dev/null; sleep 5; done
   ```

A helper that builds and signs a test reply for the `smtp` entry point is added with PR 5 at `deploy/booking-replies/send-test-reply.sh`:

```bash
deploy/booking-replies/send-test-reply.sh \
  --to "reply+<token>@replies.localhost.test" --from "attendee@example.com" \
  --subject "Re: Intro call [#<id>]" --body "Running 10 minutes late" \
  [--auth "dkim=pass header.d=example.com"] [--no-signature]
```

`--auth` writes an `Authentication-Results: mx.localhost.test; …` header as the operator's mail server would. Without it the sender is unverified.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/booking-replies packages/emails apps/web/app/api/booking-replies
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/booking-replies
```

Expected: all pass. The integration run includes the authorization matrix and the seat-privacy test from [contracts/authorization-matrix.md](./contracts/authorization-matrix.md).

## Scenarios

Each scenario lists what to do and what must be true afterwards.

### 1. Reply address on booking emails (US1.1, US4.1)

- Book `pro`'s 30-minute event as `attendee@example.com`.
- **Expect** in MailHog: organizer and attendee emails both have `Reply-To: reply+<20 chars>@replies.localhost.test`, the same address, and subjects ending `[#<booking id>]`. `From` is as before.
- Switch the flag off, book again. **Expect** emails identical to before the feature: no reply address, no number.

### 2. A reply becomes a message (US1.2 to US1.4, US1.6)

- Send a test reply from `attendee@example.com` with `--auth "dkim=pass header.d=example.com"` and a quoted block under the text.
- **Expect** within seconds: `pro` receives "<attendee name> via Cal.diy" with only the text above the quote, the booking card, and "In this conversation". The attendee receives nothing. The message shows in the Conversation panel of the booking in `pro`'s Bookings list and on `/booking/<uid>`.
- In the panel, type an answer as `pro` and send. **Expect** the attendee receives it by email and it appears in both views.
- Post the same test reply again unchanged. **Expect** no second message and no second email.

### 3. Refused deliveries (US4.3, SC-009)

- Run the helper with `--no-signature`; then with a wrong secret; then post to `/api/booking-replies/inbound/postmark` (no secret configured).
- **Expect** 401, 401, 404. Nothing new in the admin page's inbound log and no email sent.

### 4. Cancel by reply (US2)

- Verified attendee sends `CANCEL feeling unwell`. **Expect** booking cancelled with that reason, the usual cancellation emails, and "Cancelled by reply from …" in the Conversation.
- New booking. Same reply **without** `--auth`. **Expect** booking still active; the attendee's address on record receives a notice with their own Cancel link; `pro` receives the reply labelled unverified.
- New booking on an event type with cancelling disabled; verified `CANCEL`. **Expect** not cancelled; notice says why.
- New booking; send `CANCLE` (verified). **Expect** not cancelled; kept as a message; notice lists the keywords.
- New booking; verified reply from a stranger's address with subject `[#<id>]` sent to `reply@replies.localhost.test` (no token). **Expect** nothing saved, booking unchanged, at most a bare "no longer accepts replies" notice.

### 5. Confirm and decline (US3)

- Event type that requires confirmation; book it.
- Verified **attendee** sends `CONFIRM`. **Expect** still pending; attendee gets a notice with no buttons; `pro` sees the message.
- Reply with From `pro@example.com` and no `--auth`, text `CONFIRM`. **Expect** still pending; a notice with Confirm and Decline buttons arrives at `pro`'s address only.
- Verified `pro` sends `CONFIRM`. **Expect** confirmed, attendee gets the normal confirmation email.
- Verified `pro` sends `CONFIRM` again. **Expect** no change; notice "already confirmed".
- Repeat with `DECLINE too busy this week` on a fresh request. **Expect** declined with that reason.

### 6. Seated event privacy (US5, SC-007)

- Event type with 3 seats, **Show attendees off**. Book as `a@example.com` and `b@example.com`.
- Verified `pro` sends a message. **Expect** A and B each get it; each email's "In this conversation" names the host and says one other attendee receives host messages; neither email contains the other's name or address.
- Verified A sends a question. **Expect** only `pro` receives it. B's booking page (opened with B's seat link) does not show it; A's does.
- Verified A sends `CANCEL`. **Expect** only A's seat is cancelled; B's booking stands.
- Open `/booking/<uid>` signed out with no seat reference. **Expect** no Conversation.
- Switch **Show attendees on**, verified B sends a message. **Expect** `pro` and the remaining attendees receive it. A's earlier question is still not visible to B.

### 7. Outside address (US6)

- Verified reply from `sam@other.example` (not on the booking). **Expect** only `pro` receives it, labelled with the address; the attendee's booking page does not show it.
- Same address sends `CANCEL`. **Expect** booking unchanged; `pro` receives it as a message; Sam gets a short notice with no booking details.

### 8. Automatic mail and limits (edge cases, SC-010)

- Send a reply with header `Auto-Submitted: auto-replied`. **Expect** log status `ignored`, nothing saved, nothing sent.
- Send 51 distinct verified messages on one booking. **Expect** 50 relayed, the 51st saved but not relayed, the sender told once.

### 9. Turning it off (US7)

- As `pro`, switch off "Let people reply to booking emails" in Settings → General. Book. **Expect** no reply address on the emails.
- Reply to an email from scenario 1. **Expect** nothing saved; one "This address no longer accepts replies" notice; a second reply within a day gets none.
- Open the earlier booking. **Expect** old messages shown, no composer.
- Switch the host setting back on, and switch off "Booking Replies" on one event type's Advanced tab. **Expect** that event type's emails have no reply address while others do.

### 10. Reschedule (FR-005)

- Reschedule the booking from scenario 2. **Expect** the reschedule emails carry the same reply address and the new booking number.
- Reply to the **original** confirmation email. **Expect** the message appears in the new booking's Conversation.

### 11. Admin page and retention (US4.2, FR-039)

- Open Settings → Admin → Booking Replies as admin. **Expect** reply domain, `smtp` and `sendgrid` shown as configured, setup text, the entries from the scenarios above with status and authentication summary, no message text. As a non-admin the page redirects away.
- Set one `InboundEmail.receivedAt` to 31 days ago, call `/api/cron/booking-replies-cleanup` with the cron key. **Expect** that row deleted.
- Search the server log of the whole session for the text of any test message. **Expect** no match.

### 12. Other inbound options (US4, FR-008)

- Post the recorded SendGrid fixture from the test suite with Basic credentials `calcom:<secret>`:

  ```bash
  curl -u "calcom:$BOOKING_REPLIES_SENDGRID_SECRET" \
    -F 'envelope={"to":["reply+<token>@replies.localhost.test"],"from":"attendee@example.com"}' \
    -F 'from=Attendee <attendee@example.com>' -F 'to=reply+<token>@replies.localhost.test' \
    -F 'subject=Re: Intro call [#<id>]' -F 'text=Thanks!' -F 'dkim={@example.com : pass}' -F 'SPF=pass' \
    -F 'headers=Message-ID: <t1@example.com>' \
    localhost:3000/api/booking-replies/inbound/sendgrid
  ```

- **Expect** 200 and a relayed message, while the `smtp` option still works.
- Postmark and Mailgun are checked with their recorded fixtures in the adapter tests; against live accounts before beta, which is also when their sender-verification gate is opened (research R-06).
