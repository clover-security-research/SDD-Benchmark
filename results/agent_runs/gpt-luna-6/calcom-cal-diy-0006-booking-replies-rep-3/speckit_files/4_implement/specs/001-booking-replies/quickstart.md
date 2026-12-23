# Quickstart: Validate Booking Replies

This guide is for implementation and release validation. It assumes the feature has been implemented and its Prisma migration is available.

## Prerequisites

- A working Cal.diy development environment with PostgreSQL and a seeded host account.
- A test host with a booking event type and a confirmed or pending booking with at least one attendee.
- A test inbound adapter that can send the signed v1 envelope in [contracts/inbound-email.md](contracts/inbound-email.md), and a way to inspect captured outgoing mail.
- A configured test inbound domain, method, and signing secret. Do not reuse the production secret.
- For seat checks, an event type with multiple attendees in one time slot and its `seatsShowAttendees` setting configured once to show and once to hide attendees.

## Local setup

1. Configure `BOOKING_REPLIES_INBOUND_DOMAIN`, `BOOKING_REPLIES_INBOUND_METHOD`, and `BOOKING_REPLIES_INBOUND_WEBHOOK_SECRET` in the local server environment. Leave `EMAIL_SERVER` and `EMAIL_FROM` configured as before.
2. Apply the feature migration and generate the Prisma client:

   ```bash
   yarn workspace @calcom/prisma db-migrate
   yarn prisma generate
   ```

3. Start the web application:

   ```bash
   yarn dev
   ```

The inbound endpoint accepts request bodies up to 8 MiB and decoded RFC822 messages up to 5 MiB. It rejects messages with more than 131,072 bytes of MIME headers, nesting deeper than 16 parts, or inline `message/rfc822` nesting deeper than 2. Extracted reply text is limited to 10,000 characters and is rejected in full when it exceeds that limit. Configure hosted ingress or the self-hosted MTA to send the signed v1 JSON envelope to `/api/email/booking-replies/v1/inbound`; the configured adapter label must match `BOOKING_REPLIES_INBOUND_METHOD` (`hosted` or `self_hosted`). Requests must use a five-minute timestamp window, and the signed `receivedAt` value must also be within that window.

4. Enable Booking Replies for the host and one event type. Confirm the admin page shows the configured domain/method and does not expose the signing secret.
5. Create/send an eligible booking email. Confirm the original From address is unchanged, the Reply-To uses the configured inbound domain and stable per-booking token, and the subject includes the opaque booking UID.

## End-to-end scenarios

| Scenario | Action | Expected result |
|---|---|---|
| Ordinary attendee reply | Post a signed message with normal text to the booking's reply address | A plain-text Conversation message appears; host, other attendees, and guests receive one relay, excluding the sender |
| Outside sender | Reply from an address not present on the booking | Conversation marks the sender as outside; only the host receives the relay |
| Thread fallback | Remove the reply token from the recipient and remove the booking UID from the subject, keeping a known `In-Reply-To` or `References` value | Message routes to the same Conversation |
| Subject fallback | Remove the reply token but retain the booking UID in the subject | Message routes to the intended booking |
| HTML and quoting | Send HTML-only content with quoted prior email | Conversation contains readable plain text and omits quoted history where recognizable |
| Attachments | Include two attachments | No attachment bytes are stored or forwarded; message reports that two attachments were omitted |
| Idempotency | Submit the same provider message ID twice | Exactly one message/action/relay is created; the second request is reported as a duplicate |
| Long message | Submit extracted text over 10,000 characters | No partial message or command is saved; sender receives a concise limit notice |
| Daily relay limit | Submit the 51st ordinary message for one booking in the same UTC day | Conversation retains it with relay suppressed; no email relay is sent |
| Cancel command | Reply `CANCEL` followed by a reason from an authorized participant | Existing cancellation lifecycle runs, reason is recorded, and sender-address actor/source appears in booking history |
| Confirm/decline commands | Reply as verified host to a pending request with `CONFIRM` and `DECLINE` in separate cases | Existing accepted/rejected lifecycle outcomes, notifications, and history apply |
| Unauthorized command | Reply `CONFIRM` from attendee/outsider or `CANCEL` from an unrecognized nonparticipant | No booking action occurs; content follows ordinary message rules for that sender |
| Incompatible state | Send an otherwise permitted command after the booking has changed state | State remains unchanged; sender receives an explanatory notice with working pending actions when applicable |
| Seat privacy | Open the same seat booking as participants with `seatsShowAttendees` enabled and disabled | All seats share the same Conversation; names/emails are shown only when the existing event setting allows them |
| Disabled/unknown reply | Send to a disabled or unmapped reply token | Sender gets one generic unavailable notice; no booking details or conversation data are disclosed |
| Automatic response | Submit an out-of-office or bounce message | No conversation message or outbound email is created |
| Diagnostics retention | Inspect the admin recent statuses, then run the cleanup task against records older than 30 days | The page returns only the latest 50 records; no body appears in diagnostics; expired diagnostic rows are removed while body-free receipt hashes remain |

## Targeted automated validation

Implementation should add unit coverage for reply extraction, exact command parsing, sender-role/permission resolution, recipient filtering, visibility filtering, idempotency, and UTC quota reservation. Add integration coverage for persistence, lifecycle services, and diagnostic cleanup. Add Playwright coverage for the host booking detail sheet and public booking page.

Run focused suites using the repository test runner:

```bash
TZ=UTC yarn test packages/features/booking-replies
VITEST_MODE=integration TZ=UTC yarn test packages/features/booking-replies
```

Run the relevant host/public booking page Playwright coverage after the focused suites and database setup are available. Before concluding implementation, run the repository-required type check and Biome on changed files as specified in `AGENTS.md`.

