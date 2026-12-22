# Time Tracking Validation Guide

Run these checks after implementation. Start from the repository root with Docker Compose v2, Node 22.22.0 and Corepack. Follow the local environment instructions in [CONTRIBUTING.md](../../CONTRIBUTING.md).

```bash
./setup.sh
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Register an instance admin at `http://localhost:3001/god-mode/`, then sign in to the web app at `http://localhost:3000`. Enable the Time availability setting for the deployment and tracking on two private projects. Give the contributor membership in one project and eligible guest access in the other. Create an active lead on each, a workspace default approver, a separate workspace admin, a billing manager and an ordinary viewer with one-project access. Seed a closed or archived item, a disabled-project item, a mapped estimate, overlapping labels, and dated USD/EUR rates with missing-rate and contractor cases. Use the [data model](data-model.md) and [contract](contracts/api.md) for field and file details.

## Browser and API scenarios

1. **Worklog and timer.** As the guest log `1h 30m` on the closed item. Verify the 90-minute row, identity, estimate and remaining time. As the billing manager verify authorized value, then verify the ordinary viewer sees hours only on the same item. Use two sessions of the same account to replace a timer, including across workspace boundaries. Confirm exactly one prior entry and the same new timer in both. Block a stop save by approving its week and verify elapsed time survives the failed save. Exercise integration CRUD with an API key, including disabled, inaccessible and approved cases.
2. **Grid and import.** Add two items by link, identifier and UUID, then refresh. Each identity appears once and an empty row survives. Seed a 30-minute manual entry and 15-minute grid entry. Change the cell to 60 minutes and verify its two entries are 30 minutes each. Import that same cell twice alongside an invalid reference. Confirm valid cells converge, invalid rows show reasons, and an attempt below independent minutes is rejected. Clear a grid-only cell and verify the row remains.
3. **Routing, review and locks.** Submit a mixed-project week and a zero-hour week. Verify dominant lead or fallback assignment and capture in-app and test email delivery. Open a submitted sheet in the lead's browser, change the week as its author and attempt approval from the old page. Bulk-approve a current and stale week. Verify per-week results, queue refresh, approval version, detail scoping and audit. Reject with a reason, adjust the dominant project and resubmit to verify fresh routing. Attempt date moves and item deletion with approved time from app and integration routes.
4. **Export and reports.** Open one saved definition as each viewer and as finance. Check totals against project access and repeat the request immediately after revoking a grant or project membership. Generate export files with a missing rate and verify a finance-only blocker. Fix the rate and regenerate. Compare both sides of the rate effective date, currency buckets, approved-only membership, and billable plus non-billable payout hours. Reopen before sending to invalidate the affected export, and attempt reopen after send to confirm refusal. Verify concurrent reopen and send accept one consistent outcome. Validate Xero output against the test organization's invoice-import template.
5. **Calendar.** Use an authorized local fixture server with timed busy, free, all-day, recurring and overridden occurrences, including a DST change. Confirm only eligible occurrences from the current and previous weeks are suggested. Convert, repeat and confirm one entry per occurrence. Run sync twice within a minute. Verify throttling, display of sanitized failure text for a failed response, automatic pause after ten consecutive failures and owner notification. Disconnect and verify converted entries remain. Use mocked transport tests for denial and redirect policy.
6. **Rollout parity.** Run the same fixture with Cloud and self-managed gates allowed. Compare entries, approval state, report totals and export totals. Disable each relevant setting and verify the affected UI and service behavior, including scheduled calendar jobs.

## Automated and performance checks

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm api-tests pytest -m contract
pnpm check:lint
pnpm check:types
pnpm check:format
pnpm --filter=@plane/i18n sync:check
```

Use PostgreSQL transaction tests with separate connections for timer replacements, concurrent cell writes, approval versus correction, and reopen versus send. Run the app and API-key contracts against matching authorization cases. Confirm private file access on a revoked grant and validate report cache isolation with different permission sets. See the repository's [API test guide](../../apps/api/tests/RUNNING_TESTS.md).

For the release benchmark, seed 2 million entries in one workspace distributed across projects, people, dates and approval states, with dated rate changes. Measure request latency for cold and reused built-in and saved reports, including a burst of 60 equivalent and mixed-scope viewers. Capture query plans and reuse counters. Acceptance requires under 1.5 seconds p95 and at least 80% reuse on eligible repeat opens. Reconcile uniqueness, approved-only export membership and zero unauthorized disclosures. During dogfood observe first-attempt success and sub-10-second median at the three entry points. During beta measure the submitted-to-approved median against 24 hours.
