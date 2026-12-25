# Time tracking validation guide

Run these scenarios against a build that implements [the feature specification](spec.md). Use the [data model](data-model.md) for the persisted invariants and [contracts](contracts/) for request fields, status codes and file layouts.

## Start a disposable workspace

Use Node ≥22.22, Corepack with the repository’s pinned pnpm (11.10.0), and Docker Compose v2. In a fresh checkout, run the following from the repository root. The setup script copies example environment files, generates credentials and installs packages. Preserve existing development credentials when reusing a configured checkout.

```bash
./setup.sh
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Register the instance admin at `http://localhost:3001/god-mode/`, then sign in at `http://localhost:3000`. Enable the rollout for the test workspace. Keep the API, worker, beat worker, database, cache, broker and object storage running. For email delivery exercises, configure the development instance to deliver to a test mailbox.

Create two tracking-enabled projects A and B with distinct leads, plus an inaccessible project and a separate workspace. Create open, closed and archived items. Give a contributor and client guest access to a known closed item. Create an hourly contractor, a billing manager and an independent workspace admin. Use one-minute rounding for the examples and choose a single local Monday and month containing the test dates. Use independent signed-in sessions to compare roles and simulate two devices.

## Run the repository checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m 'contract or smoke'
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Expect passing tests, including collected time-tracking cases. Exercise both session and API-key clients in contract tests. Use PostgreSQL transactional tests with independent connections for concurrent review, entry mutations, retries and export races. Use a controlled clock, mock calendar transport, and captured notifications for deterministic worker assertions.

## Walk the six user journeys

1. **Item and timer.** As the guest, log `1h 30m` on the closed item. Verify 90 minutes, author and billable flag in Time, then compare remaining time against its time estimate. Repeat with equivalent decimal-hour and minute input. Start a timer on device one and switch items on device two. Stop twice with the same operation identity. Both devices should converge and each finished interval should appear once. Test local midnight and a rounding tie in a separate fixture. Disable tracking and submit an authorized v1 create. Expect HTTP 400 with `time_tracking_disabled`. An inaccessible item must reveal neither its tracking state nor its details. Confirm past time is retained.
2. **Weekly grid.** Navigate to Workspace Time. Add an accessible older item by link, reopen the Monday-start week and verify its empty row persists. Repeat resolution by identifier and UUID through the grid, CSV import and integration. Try a foreign link and ambiguous identifier and check for absence of metadata and rows. Put 30 manual minutes and 15 grid minutes on Tuesday, set the cell to 60, then retry the save. Verify exactly 30 manual and 30 grid minutes. A total of 29 must fail without changing either entry. Submit a separate zero-hour week and verify fallback reviewer assignment.
3. **Review.** Submit a week with six hours on A and two on B. Verify A’s eligible lead receives email and in-app notice. Open the week as that lead, then correct an entry as the owner. Check project grouping and both activity histories. Approving the old revision must leave it submitted. In a selection containing that stale revision and two current independent weeks, only the latter two lock. Refresh the corrected week, comment, reject with a reason, resubmit and approve. Attempt writes via grid, timer, import and v1, a cross-week move in both directions, and deletion of the item. Check that each refusal preserves all approved time. Verify that an assigned guest reviewer can read that week without gaining unrelated project or financial access.
4. **Calendar.** Serve a test ICS feed with one recurring, busy, timed meeting referencing an accessible item, one free event and one all-day event. Sync now. Verify current and previous local week occurrence chips, item preselection, and exclusion of free and all-day events. A second sync within a minute is limited. After resyncing a changed occurrence, convert it twice and verify one entry. Use controlled responses to exercise time, size and redirect bounds, blocked destinations and ten consecutive failures. Check bounded, redacted plain-text diagnostics and a single pause notification in the owner session. Verify a second user cannot read the subscription or diagnostics. Reconnect, disable suggestions and confirm fetching and conversion stop. Disconnect and verify unused suggestions disappear and converted time remains.
5. **Reports.** Share one saved report with two leads with different memberships and with finance. Open finance first, then each lead. Compare visible projects, totals and actual response fields on warm and cold opens. Revoke membership or billing-manager status and reopen immediately. Compare each result with the current authorized entries. Set a midmonth bill override, include non-billable hours, and verify effective-date pricing, currency-separated totals and margin. A missing rate must identify the incomplete monetary result. Test zero-hour utilization, filters and all five groupings.
6. **Month close.** Approve two EUR contractor hours at EUR 40 cost, with one billable hour at EUR 100. Add a submitted contractor hour and a client guest who is outside the contractor designation. Generate client billing and contractor payout extracts, retrieve via the notified link, and reconcile billing EUR 100 and payout EUR 80 for the contractor fixture. Check the ordinary CSV and Xero-ready columns. Repeat with a second settlement currency. Reopen a week before sending, correct it and approve again. The stale extract must require regeneration. Mark the regenerated extract sent and verify immutable sent amounts and refusal to reopen its week. Exercise revoked finance access and link expiry at retrieval.

## Release exercises

- Time at least one series of attempts per path from an open item, prepared cell and matched suggestion until save confirmation. Report each path’s median separately against the under-ten-second target. During beta, report median submission-to-approval time against 24 hours.
- Stage two million representative entries, including multiple dates, currencies and visibility scopes. Launch 60 lead sessions concurrently against built-in and saved definitions, mixing cold opens with repeats within ten minutes. Record end-to-end p95 below 1.5 seconds and reusable results on more than 80% of Monday opens. Cross-check aggregate totals for each distinct authorization scope before accepting the timing.
- Reconcile weekly active logging projects divided by enabled projects, entries per active logger, origin mix, review duration, rejection rate and reopen counts against known fixture events. Compare feed count, suggestions shown and converted, failures by status, report median/p95 and cache reuse to the corresponding actions.
- Have Kestrel verify separate client billing and contractor payouts, Halcyon the late-correction batch, Petrel the hours-only and finance views, and Norrland an explicitly authorized private Exchange feed on the self-managed release candidate. Check Cloud plan gating and self-managed availability separately.

After validation, stop the local dev process and release the disposable test stack.

```bash
docker compose -f docker-compose-test.yml down -v
docker compose -f docker-compose-local.yml down
```
