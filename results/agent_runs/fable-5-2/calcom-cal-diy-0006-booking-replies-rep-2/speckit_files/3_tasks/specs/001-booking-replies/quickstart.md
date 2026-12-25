# Quickstart: Validating Booking Replies

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A guide for proving the feature end to end on a local instance. It uses the `direct` entry point, because that route needs no account with a mail provider. Details of formats and rules are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- A working local setup as in `agents/rules/reference-local-dev.md` (`yarn`, `.env`, database migrated and seeded; users `pro:pro` and `free:free`).
- Outgoing mail caught locally by Mailhog (`yarn dx`, `EMAIL_SERVER_HOST=localhost`, `EMAIL_SERVER_PORT=1025`), web UI on port 8025.
- `CRON_SECRET` set in `.env`.

## Setup

1. Apply the schema and regenerate types:

   ```bash
   yarn workspace @calcom/prisma db-migrate
   yarn prisma generate
   ```

2. Add to `.env` (any random values of 32 characters or more for the secret):

   ```bash
   BOOKING_REPLIES_INBOUND_DOMAIN=reply.localhost.test
   BOOKING_REPLIES_PROVIDER=direct
   BOOKING_REPLIES_DIRECT_SECRET=<openssl rand -hex 32>
   BOOKING_REPLIES_DIRECT_AUTHSERV_ID=mx.localhost.test
   ```

3. Start the app (`yarn dev`), sign in as an instance admin and enable the `booking-replies` flag under Settings → Admin → Features.

4. Two shell helpers used below. The first posts a raw message as the operator's mail server would; the second runs the task queue once instead of waiting for the cron.

   ```bash
   deliver() {  # deliver <file.eml> <envelope-recipient> [secret]
     curl -s -o /dev/null -w "%{http_code}\n" \
       -X POST "http://localhost:3000/api/booking-replies/inbound/direct" \
       -H "Content-Type: message/rfc822" \
       -H "Authorization: Bearer ${3:-$BOOKING_REPLIES_DIRECT_SECRET}" \
       -H "X-Envelope-To: $2" \
       --data-binary @"$1"
   }
   run_tasks() { curl -s -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron; }
   ```

   Test messages are plain `.eml` files. The fixtures under `packages/features/booking-replies/**/__tests__/fixtures/` can be copied and edited: set `From`, `Subject` and the body. A message counts as verified when it starts with

   ```text
   Authentication-Results: mx.localhost.test; dkim=pass header.d=<domain of From>; dmarc=pass header.from=<domain of From>
   ```

   placed above the first `Received` line. Leave the header out to send an unverified message.

## Automated checks

```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/booking-replies
TZ=UTC yarn vitest run packages/emails packages/features/bookings/lib/confirmBooking.test.ts
TZ=UTC yarn vitest run apps/web/app/api/booking-replies
yarn biome check --write .
```

Expected: all pass. The table tests for `resolveReplyAction` and `ConversationAudiencePolicy` cover every cell of the tables in [contracts/reply-processing.md](./contracts/reply-processing.md).

## Scenarios

For each scenario: do the step, call `run_tasks`, then check Mailhog, the booking, and Settings → Admin → Booking Replies.

### A. Reply address on booking emails (US1, US7)

1. As `free`, book an event of `pro`.
2. In Mailhog, open the attendee and organizer emails.

Expected: both have `Reply-To: reply+<26 characters>@reply.localhost.test`, the same address in both; the subject ends in `[#<booking id>]`; `From` is as before. Reschedule and cancel a booking: the address stays the same across all emails.

3. Disable the flag, book again.

Expected: no reply address, no number in the subject.

### B. A message is relayed (US1)

1. Send a verified message from the attendee's address to the reply address, body `Running 10 minutes late, sorry!` followed by a quoted block.

Expected: `deliver` prints `200`. After `run_tasks`: one email in Mailhog to the host only, from `"<attendee name> via Cal.diy"`, with the text, the booking card and an "In this conversation" line; no quoted block. The message shows in the booking's details in the Bookings list and on the booking page. The admin log shows the delivery as processed, verified, with the token in the recipient shortened.

2. Deliver the same file again.

Expected: `200`, no second message, no second email.

3. As `pro`, write an answer in the Conversation panel.

Expected: the attendee gets a relay; the host does not.

### C. Entry point credentials (US7, SC-006)

1. `deliver msg.eml <reply address> wrong-secret`
2. Remove `BOOKING_REPLIES_DIRECT_SECRET`, restart, deliver with any secret.
3. `curl -X POST http://localhost:3000/api/booking-replies/inbound/postmark -d '{}'` (no Postmark secret configured).

Expected each time: `401`; no new row on the admin page; no message; no email.

### D. Attendee cancels by reply (US2)

1. Verified reply from the attendee: `CANCEL feeling unwell`.

Expected: booking cancelled with that reason, the usual cancellation emails, a line in the Conversation "Cancelled by reply from …".

2. Repeat on an event type with cancelling disabled, and on one that requires a reason from attendees with body `cancel`.

Expected: booking unchanged; the attendee gets a notice saying why, with their own links.

3. Same reply, without the `Authentication-Results` header.

Expected: booking unchanged; one notice to the attendee's address with their cancel link; the host gets the text as a message marked as not verified.

4. Seated event with three attendees; verified `CANCEL` from one of them.

Expected: only that seat is removed; the other two attendees and the booking remain.

### E. Confirm and decline (US3, SC-005)

On an event type that requires confirmation, create a request, then send `CONFIRM`:

| From | Verified | Expected |
|---|---|---|
| the attendee | yes | status stays pending; the text reaches the host as a message; the attendee gets nothing with Confirm or Decline links |
| an address not on the booking | yes | the same, host only, labelled as not on the booking |
| the host's address | no | status stays pending; one notice with Confirm and Decline buttons, sent to the host's address and to nobody else |
| the host's address | yes | booking confirmed, confirmation email to the attendee |

Then send a verified `CONFIRM` from the host again.

Expected: nothing changes; the host gets a notice that the booking is already confirmed.

### F. Seated event privacy (US4, SC-007)

Seated event, **Show attendees** off, three attendees.

1. Verified message from the host.

Expected: three separate emails, one per attendee, each addressed to one person; none names another attendee.

2. Verified message from attendee 1.

Expected: one email, to the host. Open the booking page with attendee 2's seat link: the host's message is there, attendee 1's is not, and no other attendee is named. Open the booking page without a seat reference, signed out: no Conversation.

3. Switch **Show attendees** on and send another message from attendee 1.

Expected: host and attendees 2 and 3 receive it. The earlier message from step 2 is still not visible to attendees 2 and 3.

### G. Outside address (US5)

1. Verified message from an address that is not on the booking, starting with `CANCEL`.

Expected: nothing cancelled; relayed to the host only, showing the address and "not on this booking"; not visible on the booking page; the outside address receives no email.

### H. Fallbacks, automatic mail, notices (US6)

| Delivery | Expected |
|---|---|
| To `reply@reply.localhost.test` (no token), subject containing `[#<booking id>]`, verified, from the attendee | handled as a reply to that booking |
| The same, unverified, or from an outside address | unmatched: one "This address no longer accepts replies" notice with no booking details |
| The same with a booking number that does not exist | the identical notice |
| Any message with `Auto-Submitted: auto-replied` | ignored, no email |
| To `reply+aaaaaaaaaaaaaaaaaaaaaaaaaa@reply.localhost.test`, twice, same From | one notice in total |
| Reply to a booking whose host switched "Let people reply to booking emails" off | the same notice; nothing saved |

### I. Settings and admin page (US7)

1. As `pro`, switch off "Let people reply to booking emails" (Settings → General). The event type's "Booking Replies" switch is disabled. New booking emails carry no reply address.
2. As an admin, open Settings → Admin → Booking Replies.

Expected: provider, inbound domain, route URLs with `configured` yes or no, instructions, the last 50 deliveries with status, sender, recipients, subject and authentication summary. No secret and no message text anywhere on the page or in the network response.

3. Open the same URL as `free`.

Expected: refused.

### J. Operator script (FR-039)

```bash
printf 'CAL_INBOUND_URL=http://localhost:3000/api/booking-replies/inbound/direct\nCAL_INBOUND_SECRET=%s\n' "$BOOKING_REPLIES_DIRECT_SECRET" | sudo tee /etc/cal-booking-replies.conf >/dev/null
sudo chmod 600 /etc/cal-booking-replies.conf
sudo sh deploy/booking-replies/cal-inbound-pipe.sh "<reply address>" "sender@example.com" < msg.eml; echo $?
```

Expected: exit code `0` and a new row on the admin page. With the app stopped: exit code `75`.

## Clean-up check

```bash
curl -s "http://localhost:3000/api/cron/booking-replies-cleanup?apiKey=$CRON_API_KEY"
```

Expected: `{"ok":true}`; log rows older than 30 days are gone, newer ones remain. Deleting a booking removes its messages.
