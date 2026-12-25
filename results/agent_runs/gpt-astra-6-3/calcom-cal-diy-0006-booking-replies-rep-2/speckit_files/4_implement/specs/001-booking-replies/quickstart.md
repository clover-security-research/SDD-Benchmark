# Booking Replies validation guide

Run after implementation from the repository root using compatible Node, Corepack, disposable PostgreSQL, local mail capture, sandbox payment/calendar accounts and a running Tasker processor. Use isolated test mailboxes for inbox timing. Never use production recipients.

```bash
corepack enable
yarn install --immutable
test -f .env || cp .env.example .env
```

Set local database URLs, application secrets and test SMTP in the development environment before migration. Configure the proposed BOOKING_REPLIES_DOMAIN and BOOKING_REPLIES_ENABLED=true, all three sandbox provider credentials and the trusted local pipe per [mail contract](contracts/mail.md). Enable the due-work poller. Use one admin, a host with a verified alias, an attendee, a guest and an unrelated mailbox.

```bash
yarn db-deploy
yarn prisma generate
TZ=UTC yarn test booking-replies
yarn type-check:ci --force
yarn dev
```

The test filter targets the planned feature suite. Include parser fixtures, authorization projections, concurrent database claims, quota rollover and failure injection. Run Biome on changed code paths. With the development server running, perform these checks.

1. Create a booking and capture request, confirmation, reminder, reschedule and cancellation samples. Compare From, stable Reply-To and single number suffix. Reply to a reminder, then answer from host alias and Bookings. Check chronological counts, one copy per other person and no echo. Forward to an outsider and verify only the host sees their reply.
2. Submit the same original message through each sandbox and the local pipe while changing the selected guide. Check four receipts, one entry and one copy per recipient. Reject invalid credentials and untrusted pipe access. Strip token, then number, retaining a known parent. Verify fallback methods. Try conflicting references and an unknown token and expect only one unavailable notice per original.
3. Send HTML-only text, quoted CANCEL below Thanks, signatures, 10,001 characters, attachment-only, empty and vacation messages. Compare with [mail contract](contracts/mail.md). Race web and email at 49 messages. Check the 51st remains visible with author-only notice, automation stays silent and UTC midnight restores delivery.
4. On matched pairs of pending and paid bookings compare CANCEL feeling unwell, confirm and DECLINE unavailable with button actions. Complete mailbox verification. Compare reasons, state, fee/refund ledger, calendar, notices, workflow, webhook and EMAIL_REPLY history. Repeat with missing required reason, expired deadline, spoofed owner without proof, attendee CONFIRM and expired or reused challenges. Check [private guidance and distribution](contracts/application.md). Race a button with verification and replay original mail. Expect one transition and one set of effects. A fresh repeated command gets state guidance.
5. Create two slots, one with 20 seats. Post as host and reply as a seat holder. Count 20 copies each time including host on the second send. Inspect raw headers, links, cards and web history for hidden identities. Toggle Show attendees and repeat. Cancel one seat and verify other payments and slot remain untouched. Recheck removed seat access.
6. Disable each switch independently and unset the domain. Check old routing, new mail, blocked posting and preserved history. Verify admin-only access through page and API, newest 50 of 51 receipts, and deletion after advancing 31 days without conversation loss.
7. Inject temporary failures and lost transport acknowledgements. Verify [retry and reconciliation states](data-model.md), absence of bodies in logs and correct aggregate reports against fixture counts. Measure receipt-to-ack for every source and receipt-to-both-visibility-and-inbox for eligible mail. Require acknowledgements within 10 seconds, at least 95% within two minutes and under 2% unmatched genuine enabled beta replies. Require zero unintended disclosures or duplicate effects and at least nine of ten beta users able to identify the audience and complete a permitted action or message unaided.

## Implementation validation, 2026-12-24

The unattended implementation used the plan's proposed schema, cross-package integration and mailparser dependency. This checkout routes organizer reminders and attendee notifications through the scheduled email base classes. The workflow email service contains feedback, digest and redirect notifications, so those stayed unchanged. The admin page uses the existing (admin-layout) route group.

The disposable PostgreSQL deployment used the pre-feature schema followed by both SQL migrations. Prisma migrate diff reported no difference from the new schema. Prisma generation succeeded. For database-backed tests use a disposable database with both URLs set, a non-production reply domain, BOOKING_REPLIES_ENABLED=true and REPLY_TEST_DATABASE=true. The database switch enables tests that create and remove fixture data.

| Check | Local result | Remaining acceptance evidence |
| --- | --- | --- |
| 1 | Verified stable routing and suffix, preserved sending address, owner posting, shared-link denial and owner-only outsiders. | Capture all notification families in external test inboxes. |
| 2 | Tested provider credentials and signature age, multipart MIME, direct socket acknowledgement, duplicate receipts, fallback parents, conflicting references and invalid tokens. | Run an overlapping live provider cutover with production-sized sandbox payloads. |
| 3 | Tested HTML, quoted commands, Unicode truncation, attachment draining, automated mail and competing writes at 49 with UTC rollover. | Inspect international client samples during beta. |
| 4 | Tested inert GET, explicit POST, expired and replayed proofs, repeated completed commands, paid decline, overlapping decisions and uncertain refunds. Payment and notification calls were test doubles. | Reconcile real payment, workflow and calendar sandbox ledgers against button actions. |
| 5 | Captured isolated 20-seat relay payloads, tested audience masking, removed and ambiguous seats, and verified a paid seat cancellation preserved the peer and payment. | Verify delivery in all test mailboxes. |
| 6 | Tested disabled writes, retained history, filtered pagination, setting permissions, admin access, newest 50 of 51 and expiry after 31 days. | Check deployment configuration in staging. |
| 7 | Tested database failure, lost acknowledgements, duplicate claims and reporting denominators. | Measure source acknowledgement percentiles, inbox latency, genuine unmatched rate and usability during beta. |

UTC Vitest passed 36 feature tests across nine files. The existing cancellation regression suite passed 23 tests. Two existing confirmation tests were skipped by their suite. Four focused Playwright tests passed against a development server using headless Chromium and a disposable database with the bookings-v3 feature seeded. Changed-path Biome reported no errors. `yarn type-check:ci --force` passed. No live provider credentials, real inboxes or beta participants were used. The rollout remains disabled by default.
