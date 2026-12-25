# Quickstart: validating Booking Replies

Contracts: [inbound webhooks](./contracts/inbound-webhooks.md), [emails](./contracts/emails.md), [tRPC](./contracts/trpc.md), [configuration](./contracts/configuration.md).

## Prerequisites

- Node 22, Yarn 4, PostgreSQL, and a local mail catcher (`packages/emails/docker-compose.yml`)
- In `.env`: `BOOKING_REPLIES_DOMAIN=reply.localhost.test`, `BOOKING_REPLIES_PROVIDER=mail-server`, `INBOUND_EMAIL_MAIL_SERVER_SECRETS=<32+ characters>`, `CRON_SECRET=<value>`

```bash
yarn
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

Turn on `booking-replies` under Settings → Admin → Features.

## Automated checks

```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/booking-replies packages/emails apps/web/app/api/webhooks/inbound-email
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/booking-replies
PLAYWRIGHT_HEADLESS=1 yarn e2e booking-replies.e2e.ts
```

## Sending a test reply

Save the reply as an `.eml` file, using the Reply-To address from the mail catcher, then:

```bash
node scripts/inbound-email/deliver.mjs \
  --url http://localhost:3000/api/webhooks/inbound-email/mail-server \
  --secret-file ./inbound-secret \
  --sender priya@example.com --recipient "$REPLY_TO" < reply.eml

curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron
```

The second command processes the queue immediately instead of waiting for the scheduler.

## Scenarios

| # | Do this | Expect |
|---|---|---|
| 1 | Book as Priya with Tom; reply "Running 10 minutes late" from Priya's address | Tom gets one email from "Priya … via"; both see the message; Priya gets no copy |
| 2 | Reply to that email as Tom | Priya receives it |
| 3 | Reschedule, then reply to an email sent before the change | Same Conversation, on the new booking |
| 4 | Reply `CANCEL feeling unwell` as Priya | Cancelled with that reason; usual emails; history shows source email reply |
| 5 | Seated event with 3 seats: one attendee replies `CANCEL` | Only that seat is gone |
| 6 | Same event: host replies `CANCEL venue flooded` | Whole session cancelled |
| 7 | Card hold inside the fee window: cancel by reply as attendee, then as host | Fee charged for the attendee only, matching the buttons |
| 8 | Pending request: host replies `CONFIRM` | Confirmed, same emails and calendar event as the button |
| 9 | Pending request: send `CONFIRM` to the **attendee's** address with the host in From | Stays pending; host sees an outside message |
| 10 | Send `CONFIRM` to `reply@<domain>` with `[#<id>]` and the host in From | Stays pending; host only, marked unverified |
| 11 | Seated, Show attendees off: attendee asks a question | Others see "An attendee"; no name, address or count anywhere, including page source |
| 12 | Open a seated booking page with a seat link from a **different** booking | No Conversation |
| 13 | Send the same file twice | Second response is `duplicate`; nothing else happens |
| 14 | Change one byte of the body, reuse an old timestamp, or remove the secret | 401; no row in `InboundEmail` |
| 15 | Host replies below the quoted request email | No Confirm, Decline or Cancel link in the relayed text |
| 16 | Host replies `CONFRIM` | Relayed as a message; host also gets a notice with buttons |
| 17 | Send mail with `Auto-Submitted: auto-replied` | Logged as ignored; no email sent |
| 18 | Turn off the host setting, then reply to an old email | "This address no longer accepts replies"; new emails have today's Reply-To |
| 19 | Set a custom reply-to on the event type | Emails use it; the setting explains why Booking Replies is inactive |
| 20 | Unset `BOOKING_REPLIES_DOMAIN` | Booking emails are identical to today's |
| 21 | Open the admin page as a non-admin | Refused |
| 22 | Search logs, `Task` rows and `InboundEmail` for the message text after processing | Not found |

## Per-provider check

For Postmark, Mailgun and SendGrid, follow the admin page's instructions with a real account and a public URL, then send one genuine reply with a 20 MB attachment. Save the headers and body as a redacted test fixture; this settles the points marked **Verify** in [research.md](./research.md).
