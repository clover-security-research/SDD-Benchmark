# Time tracking validation guide

Run after implementation from the repository root with Docker Compose, Node ≥22.22.0, pnpm 11.10.0 and configured test email and private storage. Use isolated demo data and a controlled published ICS fixture.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open web on localhost:3000 and admin on localhost:3001. Confirm API on :8000, migrations complete and worker and Beat running. In a second shell run

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k time_tracking
pnpm --filter @plane/services test
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml down -v
```

Use time_tracking in planned pytest module names. Exercise the [contract](contracts/time.md) with session and API key clients. Verify [invariants](data-model.md) using independent PostgreSQL connections.

1. On both deployments enable two projects with distinct leads, a guest contractor, member, admin and billing manager. Keep a third project private. Log 90m on a closed two-hour item and expect 30m remaining. Repeat on archived work. Check v1 edits, guest denial on another person's work, admin attribution, disabled error and preserved history.
2. Switch timers from two devices concurrently. Expect one prior interval. Cross Sunday midnight and a DST transition, lock one segment and confirm no partial save. Retry after unlocking. Verify stored dates survive timezone changes.
3. Add one row by URL, UUID and code, reload and import a private reference. Expect one persistent row and no private details. With 30 timer minutes set totals to 90 then 75. Expect 45 grid minutes. Reject 29. Unpin without losing work.
4. Submit 6h/4h, move 3h to second project, check first lead's notifications and stale approval failure. Reject with reason and resubmit to second lead. Exercise tie and empty fallback. Race corrections with bulk approval of 15 weeks. Each eligible unchanged week locks once. Check individual failures, deletion refusal, revoked reviewer and admin access.
5. Sync recurring busy, free and all-day fixtures twice, convert one matched chip twice and expect one conversion. Check ambiguous choice, login HTML versus expired diagnostics, throttling, limits, ten failures, manual recovery and disconnect. Confirm owner privacy and converted work retention.
6. Approve 2 billable and 1 nonbillable contractor hours at 100 bill and 40 cost with 4 submitted hours excluded by approved filter. Expect 200 value, 120 cost, 80 margin, 2 billing and 3 payout hours. Repeat across currencies, effective dates and month boundary. Compare each CSV line to approved inputs and Xero profile. Reopen before sending and expect stale refusal. Race send against reopen and verify only one succeeds. Change rates after send and confirm original bytes and whole-week protection.
7. Warm a saved link as finance, then open as leads with different projects and a guest. Inspect JSON, choices and totals. Revoke finance and retry link and emailed download. Expect no unauthorized rows, money or file access.
8. Load two million synthetic entries through planned test factories. Replay built-in and saved opens with 60 lead sessions over several minutes, including cold starts and Monday repeats. Verify P95 <1.5 s, Monday reuse >80%, lag ≤10 minutes and matching equivalent snapshots. During beta require median approval <24 h, 90% of pilots under ten seconds unaided on each capture path and at least four of five reviewers per deployment explaining routing and identifying edits.
