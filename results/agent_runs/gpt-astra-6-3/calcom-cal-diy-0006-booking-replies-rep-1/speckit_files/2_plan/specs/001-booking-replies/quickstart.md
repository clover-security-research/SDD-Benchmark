# Booking Replies validation

Run after implementation on an isolated checkout with the repository Node and Yarn toolchain, disposable PostgreSQL, test SMTP capture with separate inboxes, provider sandboxes and Python 3 for direct delivery. Use test calendar, payment and webhook integrations. The worker command, fixture suites and configuration below are planned interfaces.

## Setup

From repository root, initialize an absent local environment file.

```sh
test -f .env || cp .env.example .env
yarn install --immutable
```

Configure local database URLs, auth and encryption secrets, web URL and SMTP in the development environment. Set BOOKING_REPLIES_ENABLED=true, BOOKING_REPLIES_DOMAIN to the test receiving domain and BOOKING_REPLIES_PROVIDER=postmark. Provision separate provider credentials and private MTA access per [interfaces](contracts/booking-replies.md). Never commit these values.

```sh
yarn prisma generate
yarn db-deploy
yarn db-seed
TZ=UTC yarn test booking-replies confirm.handler.test handleCancelBooking.test
yarn type-check:ci --force
yarn dev
```

In a second terminal run the proposed root script `yarn booking-replies:worker`. Check the admin guide and connect each sandbox. For the direct source, pipe an exported original message from the allowed MTA with `python3 scripts/booking-replies.py "$PRIVATE_REPLY_URL" < sample.eml`.

## Controlled trial

1. Book a host, attendee and guest. Compare request, confirmation, reminder, reschedule, cancellation and relay headers against disabled controls. Verify stable token, number suffix and unchanged sender. Race two legacy sends. Reply above quoted CANCEL, answer from the host alias and compare individual inboxes, signed-out booking pages and host details. Verify order, count, exclusions and private links. Forward to an outsider and check only the host sees the message.
2. Repeat through each source using distinct originals. Strip token then number to test fallbacks. Try conflicting addresses, unknown tokens and disabled settings. Expect one generic notice per rejected human original and none for automation or bounces. Verify HTML signatures, blank mail, attachment-only mail, truncation, typo hints and literal web commands.
3. Create equivalent pending, paid, unpaid, ended and seated pairs. Compare button and reply flows including authorized completion. Check reasons, payment ledger, notifications, calendars, workflows, webhooks and history against [state transitions](data-model.md). Spoofed owner mail must leave state unchanged. Guest CONFIRM becomes a message plus explanation. Race concurrent decisions and replay the same original across providers. Require zero duplicate effects.
4. Fill 20 seats and create a second slot. Host post yields exactly 20 isolated emails. Toggle attendee visibility, inspect raw headers, rendered cards, API counts and history. Require zero restricted disclosures. Try missing, stale and unrelated seat references and cancel one seat. Check future distribution. Mix web and mail through message 51, verify visible limit marker without delivery, then advance UTC midnight and verify reset.
5. Switch guide with queued deliveries. Stop and restart worker, simulate definite transient failures and an uncertain SMTP response. Check retry intervals, reconciliation and final errors. Test invalid credentials and public direct access. Inspect newest 50 of 51 receipts as admin, deny ordinary user and age records past 30 days. Confirm audit survives, logs contain no bodies and metrics match fixture counts.
6. Record receipt, HTTP acknowledgement, Conversation visibility and last inbox time across all sources. Every accepted acknowledgement must beat both deadlines and at least 95% must complete within one minute. Weekly compare genuine unmatched replies against all genuine enabled beta replies across partners (under 2%). Observe ten users without coaching. At least nine must identify recipients and finish a two-way exchange. Compare action shares with pilot baselines of 38% cancellations and 71% confirmations without treating them as release thresholds.
