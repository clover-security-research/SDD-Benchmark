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

## Local implementation trial, 2026-12-24

The implementation run used temporary loopback PostgreSQL and SMTP, test mailboxes, synthetic provider requests, and a proxy-injected direct-delivery secret. Cross-package and migration edits were authorized by the unattended implementation request. No hosted credentials were provisioned. The demo stays off by default.

- SC-001 and SC-002. One original submitted through Postmark, SendGrid, direct and Mailgun produced four HTTP 200 responses in 227, 20, 20 and 29 ms respectively, one queued operation and three duplicate receipts. These local samples cannot establish a weekly unmatched rate or provider delivery percentile.
- SC-004. A 20-seat host post produced 20 distinct SMTP recipients, Message-IDs and booking links. All messages shared one reply address. Each contained only its own attendee address. The direct Python pipe omitted attachment data. Disabling replies before worker processing produced a single inactive notice.
- SC-003. PostgreSQL tests covered concurrent proof use and quota contention, midnight reset, token allocation, owner-only literal posts and deduplication. Full billing, calendar and webhook parity and action-share baselines remain unverified.
- SC-005. No uncoached participants were available. Keep release gated on the ten-person study, partner measurements and outstanding integration checks.

Set BOOKING_REPLIES_TEST_DB=true only with a disposable migrated database for the database-backed Vitest cases.

The final focused run passed 62 tests. Two existing confirm-handler cases were skipped by their suite. The forced CI type check passed all nine tasks. PostgreSQL replay after an expired SMTP lease quarantined one uncertain delivery. Cleanup expired the 31-day-old receipt and retained the operation tombstone. A second empty database accepted the full migration over the previous schema.

The shared handlers still perform external booking effects inline. A failure between the booking mutation and the reply success record needs reconciliation. Do not enable rollout until the outstanding action durability and parity work in tasks.md is complete.
