# Quickstart: Validating Booking Replies

Checks that prove the feature works end to end. Formats are in [contracts/](./contracts/), fields in [data-model.md](./data-model.md).

## Setup

1. `yarn`, copy `.env.example` to `.env`, and set the usual database and secret values.
2. Point outgoing mail at a local catcher (MailHog, as in `packages/emails/docker-compose.yml`) with `EMAIL_SERVER_HOST` and `EMAIL_SERVER_PORT`.
3. Set `BOOKING_REPLIES_DOMAIN=replies.example.test`, `BOOKING_REPLIES_PROVIDER=mail-server` and `BOOKING_REPLIES_MAIL_SERVER_SECRET` (output of `openssl rand -hex 32`).
4. `yarn workspace @calcom/prisma db-migrate`, then `yarn dev`.
5. As an admin, switch on `booking-replies` under Settings, Admin, Flags.
6. Create `booking-replies.conf` for the delivery script (see [inbound-http.md](./contracts/inbound-http.md#own-mail-server-script)) pointing at `http://localhost:3000/api/booking-replies/inbound/mail-server`.

To reply, save a raw email whose recipient is the Reply-To address shown in MailHog, and run:

```bash
scripts/booking-replies/deliver-reply.sh '<reply address>' '<sender>' < reply.eml
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn test packages/features/booking-replies packages/features/bookings packages/emails
```

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | Book, reply as attendee with quote, signature and two attachments; reply to the relayed email as host | One email each way, new text only, "2 attachments were not included", both messages in panel and booking page |
| 2 | Reschedule, then reply to an email from before it | Same Conversation, now on the new booking |
| 3 | On a request, reply `CONFIRM` as host | Confirmed as with the button; audit entry with source "email reply" |
| 4 | Send `CONFIRM` to the **attendee's** address with the host's From | Still waiting; host's address on file receives nothing the attendee could use; message marked as outside |
| 5 | Send `CONFIRM` to `reply@…` with the booking number and the host's From | Still waiting; host's address on file gets the buttons |
| 6 | `CONFIRM` a cancelled, declined or past booking | Unchanged; host is told why |
| 7 | Three seats taken; reply `CANCEL` as one attendee | Only that seat is released |
| 8 | Same session; `CANCEL speaker is ill` as host | Whole session cancelled with the reason |
| 9 | Card-hold booking inside the fee window; `CANCEL` as attendee, then as host on a second one | Attendee: not cancelled, not charged, Cancel link sent. Host: cancelled, no fee |
| 10 | Hidden-attendee session: attendee A asks; read B's email and booking page source | "An attendee"; A's name and address appear nowhere, including page data |
| 11 | Event type hides organizer email; host replies with their address in the signature | Address absent from every attendee email and from the page data |
| 12 | Open a seated booking with another session's seat link | No Conversation |
| 13 | Seat attendee moves to another slot, then replies to an old email | "No longer accepts replies"; new slot has a new address |
| 14 | Reply from an unknown address; then a guessed number from a stranger | First: host only. Second: same notice as for a number that does not exist |
| 15 | Deliver the same email 10 times, some in parallel | One message, one email per recipient, one action |
| 16 | Post to all four routes with no, wrong and unconfigured credentials | 401, no log entry, refusal count rises |
| 17 | Send a signed delivery 20 minutes old: once never seen, once already accepted | First is processed; second has no effect |
| 18 | Unset the domain; then turn off each setting in turn | Emails identical to today; old addresses get the notice |
| 19 | Host confirms while the attendee cancels (parallel test) | Never ends as confirmed after a successful cancellation |
| 20 | Send 11 outside messages and 51 messages in one day | Limits hold; the rest is saved; host is told once |
| 21 | Search application logs after all of the above | No message text, tokens or credentials |

## Provider check, before beta

For Postmark, Mailgun and SendGrid: follow only the admin page's steps on a test domain and time it (SC-008: 30 minutes). Send a reply with a Latin-1 body and an attachment, and save the sanitized request as a test fixture.

## Cleanup check

Set one log entry's `receivedAt` to 31 days ago and call `/api/cron/booking-replies-cleanup` with the cron secret. The entry is gone and its Conversation remains. Delete a booking and check that its messages are gone.
