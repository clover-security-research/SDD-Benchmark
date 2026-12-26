# Validation after implementation

Use Node 22, Corepack, isolated PostgreSQL, disposable test mailboxes, SMTP capture, sandbox payment and calendar integrations and an internal Tasker cron. Configure the repository environment from .env.example with test values. Set the proposed inbound domain, provider credentials and instance rollout in the test environment. Never point the trial at production.

```bash
corepack enable
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
TZ=UTC yarn test packages/features/bookings/replies
TZ=UTC yarn test confirm.handler.test.ts handleCancelBooking.test.ts
yarn biome check packages/features/bookings/replies
yarn type-check:ci --force
yarn dev
```

The replies test path is planned. Run from repository root after its fixtures and migration exist. Configure the four [delivery adapters](contracts/mail.md) against the test instance and drain due jobs between observations. Compare SMTP capture, [records](data-model.md) and [page projections](contracts/application.md).

1. Create owner Tom, verified alias, attendee Priya, guest and outsider. Book a call. Inspect all lifecycle envelopes and a legacy booking mailed concurrently. Verify stable unique token and suffix, unchanged From and no changes to unrelated mail. Reply above quoted CANCEL with an attachment. Complete verification. Expect one clean copy per other participant and one entry. Answer via relay and panel. Forward to outsider and verify host-only attribution.
2. Send the same original through each adapter during a provider switch. Time acknowledgement under 10 seconds. Expect four receipts and one effect set. Repeat with invalid credentials and restricted local access denied. Strip token then subject to test fallback. Try conflicting numbers, unknown token, empty, HTML-only, attachment-only, vacation, bounce, signature and overlength command fixtures. Check neutral notices and silence against the mail contract.
3. Compare separate equivalent UI and email bookings for CANCEL feeling unwell, confirm and DECLINE unavailable. Compare state, availability, reasons, calendar, payments, notices, hooks and workflows. Try guest CONFIRM, forged owner, expired proof, simultaneous UI decision, duplicate callback, ended booking, missing reason and late cancellation. Expect zero unauthorized or repeated effects. Confirm panel CANCEL stays text.
4. Create two workshops with distinct rosters and 20 seats in one. Verify 20 announcement deliveries and host plus 19 peers for a visible question. Toggle visibility both ways, remove a participant and try wrong or missing seat references. Inspect counts, rosters, HTML and links. Expect no private leaks. Cancel one verified seat and compare all remaining payments and seats.
5. Send 51 distinct eligible posts in one UTC day. Verify 51 visible entries, 50 distributions and one author warning. Advance past midnight and verify no replay. Disable event, host, domain and rollout separately. Confirm neutral old-address replies, no feature headers or posting and preserved history.
6. Inject transient worker failures and a crash after external acceptance. Check three increasing delays, uncertain effect reconciliation and no duplicate sends or refunds. Inspect latest 50 as admin and deny non-admin access. Age diagnostics past 30 days and run cleanup. Verify preserved history and body-free logs.
7. During beta verify unmatched human replies below 2%, reconcile all measurements with fixtures and require every intended inbox exactly once. Observe at least 9 of 10 participants replying unaided and identifying recipients correctly. Each design partner must locate a delivery outcome without help.
