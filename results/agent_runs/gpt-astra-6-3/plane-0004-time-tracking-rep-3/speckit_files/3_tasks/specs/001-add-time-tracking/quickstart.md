# Time tracking validation

Run after implementation in disposable environments with Docker Compose, Node ≥22.22, pnpm 11.10, a test mailbox, private storage and controlled published calendars. From repository root on first setup run

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open web on localhost:3000 and admin on localhost:3001. Confirm API on port 8000, migrations complete and worker and beat running. In another terminal run

```bash
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
pnpm --filter @plane/services test
pnpm --filter web exec vitest run
pnpm --filter @plane/i18n sync:check
pnpm check
```

Web Vitest setup is planned. Use [contracts](contracts/time.md) for request fields and [model](data-model.md) for invariants. Repeat on entitled Cloud and self-managed 1.14 with independent admin, two project leads, guest contractor, employee and billing manager. Enable two projects, leave one disabled and keep a fourth private.

1. Log 1h 30m on a guest-visible closed item seeded with a 120-minute time estimate. Expect 90 logged, 30 remaining and no value. Repeat parsing with 1.5 and 90m. Verify archived access, disabled API reason, admin proxy edit and owner-only deletion. Switch across two browser sessions and workspaces, replay stop and verify one interval. Cross local midnight, DST and ISO year boundaries. A locked segment must roll back the whole switch.
2. Pin by link and recent search, reload and remove pins. Logged rows persist. Compare private and nonexistent lookups. Enter 90 twice over 30 timed minutes and verify 60 grid minutes. Try 29, duplicate CSV cells and one invalid date. Expect no partial changes. Submit an empty week and verify independent fallback delivery in mailbox and app.
3. Comment, correct a submitted date and batch approve 15 current weeks plus one stale version. Expect 15 locks and one refresh. Reject with reason, change dominant project and resubmit to new lead. Remove reviewer and verify admin alert. Race approval with import and check no approved sheet changed. Attempt item deletion and verify refusal.
4. Set default cost 60 and project bill override 120. Approve one billable hour and 30 nonbillable minutes. Expect billing 120 and payout 90. Include submitted, employee, second currency, missing rate and effective-date boundary cases. Check each line against exact minute arithmetic and test draft import in a Xero test tenant. Reopen before send or change rate and verify stale download refusal. Regenerate after approval, send, verify reopen blocked and revoke manager before opening old link.
5. Share a finance-warmed report with lead and guest. Inspect rows, options, totals and response keys before and after membership removal and definition edits. Verify label deduplication and undefined zero utilization. Load two million synthetic entries, replay built-in and saved runs as 60 leads within five Monday minutes, recording cold and reused responses and distinct scopes. Require p95 under 1.5 seconds and reuse above 80% without any scope leak.
6. Exercise published samples from Google, Outlook, iCloud, Nextcloud, SOGo and Exchange. Convert a recurring busy chip twice across syncs and manually match another. Expect one entry per occurrence, no free or all-day chips. Check destination policy, redirect and read limits with controlled fixtures. Simulate ten failures, verify stale state, safe diagnostics and pause notification. Recover manually, disable and disconnect. Logged entries survive.
7. On each deployment time unaided beta attempts separately for open item, prepared cell and matched chip. Require ≥90% under ten seconds per surface and ≥90% submitting a mixed week and identifying reviewer and lock. Verify weekly metrics against fixture counts, median submission to approval under 24 hours and zero private or monetary disclosure.
