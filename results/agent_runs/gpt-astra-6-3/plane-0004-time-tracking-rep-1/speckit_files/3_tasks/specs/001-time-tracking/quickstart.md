# Time tracking validation after implementation

Use an isolated checkout with Docker Compose, repository Node/pnpm and pinned uv. From repository root on first setup run the following. Configure local mail capture, private storage, calendar encryption and isolated test feeds before worker startup.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open web on port 3000, admin on 3001 and check API on 8000. In a separate terminal run the automated checks.

```bash
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
pnpm --filter=@plane/services test
pnpm --filter=@plane/i18n sync:check
pnpm check
(cd apps/api && uv run ruff check .)
```

Use [contract](contracts/time.md) responses and [model](data-model.md) invariants as assertions. Repeat on Cloud and self-managed 1.14.

1. Create two workspaces, enabled projects A and B with different leads, disabled C, a guest contractor on A/B, employee, default reviewer, independent admin and guest billing manager. Use two browser sessions for the contractor. Verify instance switch, admin-only settings, default billability and rounding. On a closed two-hour item log 1.5 hours. Expect 90 logged, 30 remaining and no money. Repeat on an archived item. C rejects even admin writes. Compare v1 and UI errors for foreign, hidden and missing items.
2. Start on A and switch from the second session to B. Replay an old stop. Expect one saved interval and B still running. Exercise cross-workspace switches and Sunday midnight with a controlled clock, including DST weeks. A locked segment leaves the entire interval pending. Verify simultaneous first starts and moves against approval with independent database connections.
3. Add the same empty row by link, identifier and UUID. Reload and expect one row. With 30 timed minutes enter 60 then 45 and expect 75 total. Clear to 30. Import a CSV with header reference,date,minutes and duplicate item/day lines. Expect numbered errors and no writes. Correct it and verify one replacement.
4. Submit zero hours and verify fallback. Submit equal project minutes with B created last and verify B lead receives email and in-app notification. Correct while open, attempt stale approval, refresh, comment, reject with reason and resubmit. Bulk approve alongside an already rejected week. Verify individual outcomes, activity, loss of reviewer access, admin queue and self-review exclusion.
5. Across a month boundary seed approved contractor hours at cost 40 with a 120 bill override, one billable and one non-billable in month. Expect billing 120 and payout 80. Add an employee, pending work, different currencies, missing rates and dated changes. Reconcile line by line and import Xero into a sandbox. Reopen before sending to invalidate files. Reapprove, regenerate and mark sent. Verify whole-week protection, item deletion refusal and byte-identical download after rate changes.
6. Share a multi-label profitability report. Compare equivalent viewers, a single-project lead and finance. Inspect network payloads, filters and unique totals. Revoke finance and project access with warm caches and retry saved links and email downloads. Expect immediate restriction.
7. Test published provider fixtures with recurrence exceptions, all-day, free and unmatched events. Double-click a matched chip, sync and disconnect. Expect one surviving entry. Verify manual throttling, inactive-owner scheduling, disabled suggestions, address and redirect checks, size/time limits, ten failures, safe diagnostics, pause notification and successful manual recovery.

## Release evidence

Record browser open-to-render times for built-in and saved reports over two million entries, including 60 equivalent leads in five Monday minutes. Require at least 95% below 1.5 seconds and Monday reuse above 80%. Check all FR-26 metrics against fixture counts and inspect telemetry for private data. Time pilot users separately on item, grid and matched chip. Require 90% under ten seconds on each, 90% independent multi-project submission, median approval under 24 hours and four of five reviewers able to explain corrections. Require exact minor-unit reconciliation, zero unapproved exported rows, zero unauthorized disclosures and all [acceptance scenarios](spec.md) passing.
