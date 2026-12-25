# Booking Replies validation guide

Run these checks after implementing the [plan](plan.md) in an isolated checkout. Use disposable bookings, a calendar sandbox and a payment test account for the financial scenarios.

## Start the test instance

Use the repository's Node environment, Corepack, Yarn and Docker Compose. From the repository root:

```sh
corepack enable
yarn install --immutable
test -f .env || cp .env.example .env
docker compose -f packages/emails/docker-compose.yml up -d
```

Complete the local secrets and database configuration described in the root README. Set the SMTP host to localhost and port to 1025, set a local CRON_SECRET, then run `yarn dx` for seeded PostgreSQL and the development server. Open localhost:3000 and inspect captured deliveries at localhost:8025. Set the instance inbound domain to a test domain you control, configure one trusted test source and enable the booking-replies flag. Keep both reply preferences on. For local queue processing, export the same CRON_SECRET in another shell and run the following after receipt and again as subsequent jobs become due:

```sh
curl --fail -H "Authorization: Bearer ${CRON_SECRET}" http://localhost:3000/api/tasks/cron
```

Use the trusted provider or private MTA to submit mail. MailHog captures outbound SMTP. Copy Reply-To, Message-ID and subject from the captured email when constructing a reply. For provider acceptance, point each provider's test delivery at its configured adapter and exercise the private MTA from inside the deployment. Use the [contracts](contracts/) for each transport's input and expected response.

## Exercise the release scenarios

| Exercise | Expected evidence |
|---|---|
| Create a host, attendee and guest booking. Send a request, confirmation, reminder, reschedule and cancellation, including mail for a booking created before migration. | Enabled mail preserves configured From, has one stable reply address per booking and a trailing booking number. With no domain or with either preference disabled, compare against the original mail headers. Old addresses return the closed notice once. |
| Reply “Running ten minutes late”, then answer from the host sheet. Repeat through Postmark, Mailgun, SendGrid and the private MTA, including a duplicate and a provider switch mid-flight. | Exactly one separate relay per eligible recipient, none to sender, one chronological entry per exchange. Inspect card, permitted links, roster, From and Reply-To. Both provider receipts retain their actual source. Mailgun success arrives in under ten seconds. |
| Remove token and try number only, then references only to booking mail and to a prior reply. Supply an unknown token with a valid number, then conflicting references. Send an automated reply, bounce, HTML with quoted CANCEL, signature, attachment-only mail, blank mail and a 10,001-character body. | Verify routing method, generic closed notice on unresolved human mail, no automated response, no action from quoted or signed text, correct attachment count, blank ignored and cleaned text capped at 10,000. |
| Reply from an assistant's outside address. On two 20-seat slots, repeat as host and seat holder with Show attendees on and off. Reply to a private question by email and through the composer. | Outside message appears only to host. Hidden-seat broadcast arrives individually. Private answers stay scoped, other seats and slots reveal no restricted sender, text, links, roster or count. Check anonymous booking views with each recipient's access and a shared link in a fresh browser. |
| On paired bookings, use buttons on one and CANCEL, CONFIRM or DECLINE on its twin. Complete required verification. Include verified secondary owner address, required/missing reason, missed deadline, ended booking, guest CONFIRM, multiple seats at one address and paid seat cancellation. Race duplicate decisions against the button. | Compare state, reason, actor, calendars, workflows, notices, webhooks, availability and actual test financial transactions. One eligible transition and set of effects. Check EMAIL_REPLY audit for each recognized attempt. Unauthorized text follows ordinary scope, with private explanation. No authority from From alone. |
| Send 51 distinct ordinary messages to one booking on one UTC day, retry a delivery, then send one after UTC midnight. Simulate transient failures before and after recording a delivery outcome. | First 50 messages distribute; all eligible entries remain visible, limited sender receives notice, next UTC day opens a new allowance. Retry schedules increase, with at most three retries. Compare recipient counts and downstream receipts across worker restarts. |
| As admin, inspect more than 50 receipts, including ignored and failed deliveries. Run retention against rows aged over 30 days, then repeat as ordinary host. | Latest 50, newest first, include actual source, routing/diagnostics and reported authentication. Old diagnostics expire independently of Conversation/audit. Ordinary host cannot query them. Search captured application logs for a distinctive test body and expect no match. |
| Tally the fixture bookings, actions, receipts, sends and bounces. Ask one host and one attendee to exchange mail without instructions and one partner operator to locate a failed item. | Compare numeric report denominators and routing/health counts with the fixture ledger. Record independent completion and the unmatched rate as defined in [plan.md](plan.md). |

## Regression commands

Run the existing mail and action suites alongside the new feature-focused Vitest suites and follow with the CI type check. Use the focused confirm/reject browser suite when reviewing changes to the shared action path.

```sh
TZ=UTC yarn test packages/emails/email-manager.test.ts packages/trpc/server/routers/viewer/bookings/confirm.handler.test.ts packages/features/bookings/lib/handleCancelBooking/test/handleCancelBooking.test.ts
yarn type-check:ci --force
yarn e2e apps/web/playwright/booking-confirm-reject.e2e.ts
```

## Implementation evidence — 2026-12-25

The implementation used a disposable PostgreSQL database, MailHog and Chromium. The migration was also applied to a pre-feature database with an existing booking. The old booking retained a null reply token, user and event preferences defaulted on, and the operational flag defaulted off.

| Check | Local result |
|---|---|
| Transport handoff | Exercised authenticated Postmark JSON, signed Mailgun form, SendGrid gateway multipart and the private MTA socket. The MTA returned acceptance after the receipt was queued. Hosted-provider cases used fixtures. |
| Deduplication and distribution | Concurrent receipts from two adapters produced one logical operation. A duplicate composer request produced one entry. The first 50 messages reserved distribution, the 51st produced a limit notice, and advancing the quota date allowed another send. |
| Recovery | An interrupted SMTP claim was held for reconciliation. Confirming non-delivery requeued it. A transient failure scheduled a retry, which delivered to MailHog. A held booking transition rejected an inconsistent completion and released after an operator confirmed reversal. |
| Privacy and commands | Tested two private questions in a 20-seat workshop, recipient-specific answers, a visibility change and reassignment. A verified owner alias declined a pending booking through the existing action handler. Guest confirmation was denied. |
| Regression | Mail, booking-action and reply-unit suites ran together with 49 passed and two skipped. Both existing confirm/reject browser journeys passed. |

Use the three explicit provider credentials in the deployment environment: `BOOKING_REPLIES_POSTMARK_AUTH`, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`, and `BOOKING_REPLIES_SENDGRID_GATEWAY_AUTH`. The first and third contain the complete expected Authorization value. The SendGrid gateway must authenticate upstream requests and replace incoming Authorization before forwarding. Place `BOOKING_REPLIES_SOCKET` inside an operator-owned directory accessible only to the listener and the local mail transport. Selecting a provider changes the displayed setup instructions. Revoke its credential to stop trusting it.

Rollout remains off. The Jan 25 demo, Feb 22 four-partner beta, Mar 15 paid-seat and pilot comparison, and Apr 5 GA decision require separate dated observations. Local SMTP captures do not measure partner unmatched rates, unaided completion, live provider acceptance or actual financial settlement. No production cohort measurements were available during implementation.

The anonymous booking-page browser test passed in Chromium. A typed email and booking UID revealed neither fixture message. After following the mailbox link, the participant could read the participant entry, and both the HTML and the private-cache check excluded the host-only entry.

At the route-counter snapshot the isolated instance had 35 non-automated logical deliveries: 32 by token, one by number, one by message reference and one deliberately unresolved (1/35, 2.86%). The fixtures intentionally exercise failure paths and do not constitute a beta sample.

For the private MTA smoke test, both processes used the repository's installed ts-node. From the repository root, with the private socket path exported to both processes and DATABASE_URL available to the listener:

```sh
yarn ts-node --transpile-only --compiler-options '{"module":"commonjs","moduleResolution":"node","target":"ES2022"}' scripts/booking-replies/mta-listener.ts
```

In the transport process, pass each envelope recipient as a separate argument and pipe the unmodified message into stdin:

```sh
yarn ts-node --transpile-only --compiler-options '{"module":"commonjs","moduleResolution":"node","target":"ES2022"}' scripts/booking-replies/mta-pipe.ts recipient@inbound.example.org < message.eml
```

The pipe returns 0 after durable intake and 75 on a temporary failure.

The cleanup endpoint returned 401 without the configured cron credential. With the credential it returned 200 and removed the fixture receipt aged 31 days.

The forced CI type check passed all nine Turbo tasks. Biome checked the changed TypeScript and JSON and completed with advisory diagnostics.

A separate Vitest run of the existing seat, refund and no-show-fee suites together with the reply unit suite passed 55 tests. These cover application payment policy with test doubles.

A verified mailbox shared by two workshop seats had to choose a seat and supply the required reason. Cancelling the selected seat left the other seat in place and the slot accepted. The owner-alias decline also produced a lifecycle audit attributed to the verified user.

The Next.js production build completed successfully with Turbopack, including TypeScript validation and static page generation.
