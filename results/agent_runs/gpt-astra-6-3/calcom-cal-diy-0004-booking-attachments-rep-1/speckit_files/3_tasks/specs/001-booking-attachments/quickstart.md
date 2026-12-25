# Booking attachments validation

Run after implementation in an isolated checkout with repository-compatible Node, Corepack, disposable PostgreSQL, test mail capture, a signed webhook receiver and Tasker cron or worker. Use local test accounts for owner, assigned host, unrelated admin and two attendees with separate browser profiles. Configure database URLs, auth/encryption secrets, mail and cron from .env.example before deployment.

```bash
corepack enable
yarn install --immutable
test -f .env || cp .env.example .env
# Configure the isolated environment before continuing.
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

In a second terminal run the planned focused tests and type checks. Run browser coverage with repository approval and Playwright browsers installed.

```bash
TZ=UTC yarn test --run packages/features/bookings/attachments
yarn type-check:ci --force
yarn e2e booking-attachments
```

Use [contracts](contracts/attachments.md) for expected fields and scopes and [data model](data-model.md) for deadlines. Enable booking-attachments in Admin Flags.

1. Create a required two-file question and an owner workbook. Inspect public HTML and network responses for absence of workbook metadata. Try empty confirmation, disabled links, unsupported extension and exact-cap and cap-plus-one TXT files. Confirm immediate progress and server rejection. Book with a signed PDF, compare original and downloads with `cmp original.pdf downloaded.pdf`. Repeat for every allowed extension and mixed case. Open SVG and verify no script execution or application access.
2. Replay confirmation, submit foreign and expired stages, force rollback and race two additions for the final slot. Expect one claim, no failed-booking access and no overflow. Advance time 24 hours and run cleanup. Check unclaimed bytes disappear.
3. Book resource-only paid and approval events. Verify pending access and first mail before approval/payment. Remove template and compare old and new bookings. Repeat across personal, collective, round-robin, instant and recurring events. Delete one occurrence copy and check siblings.
4. Test each named provider, short shares and ordinary redirected links using controlled fixtures. Delete source after success. Simulate denied destination on redirect, oversized stream, permission HTML, 403 and timeout. All bookings stand, attempts stop within 60 seconds and mail incurs at most 90 seconds import delay. Check safe errors and redacted logs. Correct and retry, then remove during fetch and verify no resurrection.
5. Fill 40 seats with five files each. Host sees 200 submissions plus shared resources. Check two seat profiles, mismatched direct links, guessed numbers, unrelated host and admin for uniform denial outside scope. Compare ordinary shared access. Verify first and reschedule mail, calendar, conferencing and signed payloads against their respective projections.
6. Reuse across hosts with verified mailbox. Reject wrong mailbox, replay and resource reuse. Verify new number, independent bytes, stable replacement number and preservation on failure. Inspect history and signed change lists after each mutation. Reschedule including a seat move, advance past original then current start and check cutoff. Host removal still succeeds.
7. Compare Storage totals across two organized bookings. Delete as admin and check totals, old links and independent copies. Disable flag and verify existing reads but no collection. Advance clock across end +90 days and cancellation/rejection +30 days, run daily sweep twice and verify revocation, idempotence and template survival. Repeat storage checks with external adapter.
8. Record trial results for SC-004–006 including unaided first-email discovery by at least 9/10 newcomers. At GA +60 days compare adoption against 20%, Fernwood one-day requests against <5% and daily support volume against ≤63.6 from baseline 212. Validate metric counts against fixtures before rollout.
