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

## Implementation validation

- Tested against PostgreSQL 15 in the Compose test stack. The focused suite passed 49 unit and contract tests, including separate-connection races for timer replacement, grid edits, and marking an export sent versus reopening its week. The final API regression selection passed 745 tests. The 44 existing API-token and asset-role tests also passed in an isolated rerun after fixture collisions in the earlier full run. Coverage includes independent CSV row outcomes, approved-time guards, calendar recurrence across DST and replay after disconnect, current finance access for private files, and Cloud rollout and self-managed parity for reporting and export amounts.
- A headless Chromium run against the local API and web build reconciled manual work logging, an editable timer stop, exact grid totals, week submission and approval, and the approved-write lock. The ordinary contributor’s response contained hours without monetary fields. A second browser run saved a report and confirmed the same link returned identical hours and viewer-specific monetary fields. The SPA recovered from a hydration warning during the run.
- The generated migration graph and lockfile agree. Web and admin build and type checks, repository lint and format checks, and locale key parity passed. The repository's translate skill was unavailable in this checkout. Time interface labels use the locale catalog. Primary labels have locale-specific copy and some specialist labels retain English fallback.
- The export fixtures verify currency partitioning, persisted rate selection, formula neutralization and Xero CSV structure. An import into a Xero test organization remains unverified. CSV hours use six decimal places and monetary amounts use ISO 4217 minor units.
- The local rollout switch defaults on and project tracking still uses the existing opt-in switch. For a Cloud rollout fixture, set `TIME_TRACKING_CLOUD=1` and list entitled workspace slugs in `TIME_TRACKING_WORKSPACE_ENTITLEMENTS`. Authorize internal calendar host names or host and port pairs in `TIME_CALENDAR_INTERNAL_HOSTS`, then select the same destinations in workspace time settings.

### Report benchmark

The PostgreSQL and Valkey fixture contained 2,000,000 entries over 98 days, 12 projects, 36 work items, 16 contributors, three approval states, two effective dates per rate kind and 60 viewers. Two ordinary scopes covered six different projects each. The finance scope covered all 12. The burst measured the report query endpoint and included serialization, membership checks and cache lookup.

| Case | Latency | Snapshot reuse |
| --- | ---: | ---: |
| Cold hours by project, first ordinary scope | 0.98 s | Initial query |
| Cold hours by project, second ordinary scope | 0.20 s | Initial query |
| Cold finance by project | 2.58 s | Initial query |
| 60-viewer warm mixed-scope burst | 0.77 s p95 | 100% |
| 60-viewer cold mixed-scope project/week burst | 4.23 s p95 | 95% |

The representative PostgreSQL aggregation plans used parallel sequential scans of the live ledger, hash joins against visible issues, and partial and final hash aggregation. Execution times were 364 ms for the six-project scope and 498 ms for all projects, excluding finance processing and API overhead. The ordinary scope totals reconciled to 22,389,068 and 22,610,932 minutes. Finance reconciled to 45,000,000 minutes.

The warm burst met the latency and reuse targets. The cold burst exceeded the 1.5 s p95 target, so SC-004 remains open.

### Dogfood and beta gates

| Gate | Target | Status |
| --- | --- | --- |
| SC-001 routine entry | At least 90% first-attempt success and a median under 10 s at each of the three entry points | Unmeasured. A representative dogfood cohort is required. |
| SC-003 submission to approval | Median under 24 hours | Unmeasured. Design-partner beta observations are required. |

The automated fixtures do not provide participant usability or beta approval timing observations.
