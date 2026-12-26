# Validation after implementation

Use Node 22, Corepack, isolated PostgreSQL, disposable test mailboxes, SMTP capture, sandbox payment and calendar integrations and an internal Tasker cron. Configure the repository environment from .env.example with test values. Set the proposed inbound domain, provider credentials and instance rollout in the test environment. Never point the trial at production.

```bash
corepack enable
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
TZ=UTC yarn test packages/features/bookings/replies
VITEST_MODE=integration TZ=UTC yarn test packages/features/bookings/replies/replies.integration-test.ts
TZ=UTC yarn test confirm.handler.test.ts handleCancelBooking.test.ts
yarn biome check packages/features/bookings/replies
yarn type-check:ci --force
yarn dev
```

Run from repository root after its fixtures and migration exist. Configure the four [delivery adapters](contracts/mail.md) against the test instance and drain due jobs between observations. Compare SMTP capture, [records](data-model.md) and [page projections](contracts/application.md).

1. Create owner Tom, verified alias, attendee Priya, guest and outsider. Book a call. Inspect all lifecycle envelopes and a legacy booking mailed concurrently. Verify stable unique token and suffix, unchanged From and no changes to unrelated mail. Reply above quoted CANCEL with an attachment. Complete verification. Expect one clean copy per other participant and one entry. Answer via relay and panel. Forward to outsider and verify host-only attribution.
2. Send the same original through each adapter during a provider switch. Time acknowledgement under 10 seconds. Expect four receipts and one effect set. Repeat with invalid credentials and restricted local access denied. Strip token then subject to test fallback. Try conflicting numbers, unknown token, empty, HTML-only, attachment-only, vacation, bounce, signature and overlength command fixtures. Check neutral notices and silence against the mail contract.
3. Compare separate equivalent UI and email bookings for CANCEL feeling unwell, confirm and DECLINE unavailable. Compare state, availability, reasons, calendar, payments, notices, hooks and workflows. Try guest CONFIRM, forged owner, expired proof, simultaneous UI decision, duplicate callback, ended booking, missing reason and late cancellation. Expect zero unauthorized or repeated effects. Confirm panel CANCEL stays text.
4. Create two workshops with distinct rosters and 20 seats in one. Verify 20 announcement deliveries and host plus 19 peers for a visible question. Toggle visibility both ways, remove a participant and try wrong or missing seat references. Inspect counts, rosters, HTML and links. Expect no private leaks. Cancel one verified seat and compare all remaining payments and seats.
5. Send 51 distinct eligible posts in one UTC day. Verify 51 visible entries, 50 distributions and one author warning. Advance past midnight and verify no replay. Disable event, host, domain and rollout separately. Confirm neutral old-address replies, no feature headers or posting and preserved history.
6. Inject transient worker failures and a crash after external acceptance. Check three increasing delays, uncertain effect reconciliation and no duplicate sends or refunds. Inspect latest 50 as admin and deny non-admin access. Age diagnostics past 30 days and run cleanup. Verify preserved history and body-free logs.
7. During beta verify unmatched human replies below 2%, reconcile all measurements with fixtures and require every intended inbox exactly once. Observe at least 9 of 10 participants replying unaided and identifying recipients correctly. Each design partner must locate a delivery outcome without help.

## Deployment gates

Keep BOOKING_REPLIES_ENABLED=false for the January 25, 2027 demo. Before beta run scenarios 1–6 with captured SMTP and isolated calendar and payment accounts, including both visibility changes, revoked seats, late proof and concurrent decisions. Check every projected recipient, body, link and count. Require exactly one delivery per eligible mailbox and parity with UI booking actions. Block release on any unintended disclosure, repeated effect or unresolved provider call.

On February 22 enable only isolated deployments for Ledgerline, Northfield, Cohort Studio and Hartmann & Vogel. Keep shared deployments off unless tenant isolation is enforced. Require unmatched human originals below 2%, excluding disabled and automatic traffic. On March 15 review workshop privacy and seat-specific payments. Require 9 of 10 unaided participants to reply and correctly identify recipients, and every partner to locate a receipt. Target April 5 v6.5 default-on only for configured domains after SC-001–005 pass.

## Operations

Apply the migration before starting workers. Configure BOOKING_REPLIES_DOMAIN and the displayed BOOKING_REPLIES_PROVIDER independently. For Postmark and SendGrid use distinct HTTP Basic credentials at HTTPS-only endpoints. Restrict SendGrid at the proxy and discard forwarded identity headers. Configure Mailgun with its own webhook signing key. For Postfix or Exim install packages/features/bookings/replies/local.ts as mode 0750 under a dedicated account, run from the repository root with Node 22, pass envelope recipients as separate arguments and stream the message to stdin. Treat 65 as permanent and 75 as temporary. Schedule GET /api/cron/booking-replies every minute with CRON_SECRET as a Bearer token alongside internal Tasker.

Roll back by disabling the flag on every worker and web instance. Keep migrations, trusted intake, cleanup and history available. Suppress queued distribution and pending commands. Finish committed calendar, refund and notification work. Reconcile uncertain calls against provider receipts before permitting retries. Do not replay an entire booking transition.

## Validation evidence

Node 22 and Yarn 4.12 installed the locked dependencies. Prisma generated the client. An isolated PostgreSQL server accepted the feature migration on the previous schema. Local SMTP capture, internal Tasker and disposable accounts exercised the worker. Payment and calendar checks use isolated test doubles. No partner or production services were contacted.

1. Five concurrent sends for a legacy booking resolved to one token. The SMTP trial captured the provisional owner copy, challenge and guest relay. The same challenge succeeded once and failed on replay.
2. Local and hosted receipts for one original produced one entry. Tests cover original headers, plus tags, HTML, quotation boundaries, automation, Unicode limits, conflicting evidence, Basic authentication, fresh timestamp enforcement and rejected persistence. Hosted vendor delivery latency remains a deployment check.
3. A local CANCEL sick remained on hold before verification and then persisted CANCELLED with the supplied reason. Separate owner proofs changed pending bookings to ACCEPTED for CONFIRM and REJECTED for DECLINE unavailable, preserving the reason. The test slots had no external calendar references. Unit tests exercised cancellation and payment handling. Live calendar, fee and refund parity remain release gates.
4. Unit projections cover owner aliases, private seats, visibility changes and cross-slot rejection. Verify the 20-seat workshop and paid-seat provider outcomes in staging. Legacy seats without a trustworthy payment link fail closed for email cancellation.
5. PostgreSQL integration tests retained 51 visible messages, reserved 50 distributions, generated one limit notice and preserved read access after rollout was disabled. Panel text beginning with CANCEL remained literal.
6. A simulated missing receipt blocked resending before and after reconciliation. Live provider failure injection, administrative UI review and long-term cleanup still require staging.
7. The partner trial and usability observations have not occurred. Do not infer release approval from automated tests.

The affected Vitest run passed 55 tests with two skipped. The separate PostgreSQL integration test passed. Forced CI type checking passed all nine tasks and the final tRPC server compilation passed. Biome completed with warnings. The full build and browser E2E suite were not run.
