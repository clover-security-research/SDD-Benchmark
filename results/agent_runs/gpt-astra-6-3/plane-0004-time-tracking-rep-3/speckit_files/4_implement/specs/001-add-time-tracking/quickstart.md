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

The web Vitest configuration uses the workspace catalog. Use [contracts](contracts/time.md) for request fields and [model](data-model.md) for invariants. Repeat on entitled Cloud and self-managed 1.14 with independent admin, two project leads, guest contractor, employee and billing manager. Enable two projects, leave one disabled and keep a fourth private.

1. Log 1h 30m on a guest-visible closed item seeded with a 120-minute time estimate. Expect 90 logged, 30 remaining and no value. Repeat parsing with 1.5 and 90m. Verify archived access, disabled API reason, admin proxy edit and owner-only deletion. Switch across two browser sessions and workspaces, replay stop and verify one interval. Cross local midnight, DST and ISO year boundaries. A locked segment must roll back the whole switch.
2. Pin by link and recent search, reload and remove pins. Logged rows persist. Compare private and nonexistent lookups. Enter 90 twice over 30 timed minutes and verify 60 grid minutes. Try 29, duplicate CSV cells and one invalid date. Expect no partial changes. Submit an empty week and verify independent fallback delivery in mailbox and app.
3. Comment, correct a submitted date and batch approve 15 current weeks plus one stale version. Expect 15 locks and one refresh. Reject with reason, change dominant project and resubmit to new lead. Remove reviewer and verify admin alert. Race approval with import and check no approved sheet changed. Attempt item deletion and verify refusal.
4. Set default cost 60 and project bill override 120. Approve one billable hour and 30 nonbillable minutes. Expect billing 120 and payout 90. Include submitted, employee, second currency, missing rate and effective-date boundary cases. Check each line against exact minute arithmetic and test draft import in a Xero test tenant. Reopen before send or change rate and verify stale download refusal. Regenerate after approval, send, verify reopen blocked and revoke manager before opening old link.
5. Share a finance-warmed report with lead and guest. Inspect rows, options, totals and response keys before and after membership removal and definition edits. Verify label deduplication and undefined zero utilization. Load two million synthetic entries, replay built-in and saved runs as 60 leads within five Monday minutes, recording cold and reused responses and distinct scopes. Require p95 under 1.5 seconds and reuse above 80% without any scope leak.
6. Exercise published samples from Google, Outlook, iCloud, Nextcloud, SOGo and Exchange. Convert a recurring busy chip twice across syncs and manually match another. Expect one entry per occurrence, no free or all-day chips. Check destination policy, redirect and read limits with controlled fixtures. Simulate ten failures, verify stale state, safe diagnostics and pause notification. Recover manually, disable and disconnect. Logged entries survive.
7. On each deployment time unaided beta attempts separately for open item, prepared cell and matched chip. Require ≥90% under ten seconds per surface and ≥90% submitting a mixed week and identifying reviewer and lock. Verify weekly metrics against fixture counts, median submission to approval under 24 hours and zero private or monetary disclosure.

## Deployment and rollback

1. Apply the additive database migrations through `0132_time_integrity` and deploy the API. Keep the existing project switch off until access rules have been verified.
2. Deploy the Celery workers and beat schedule before the web and admin clients. Confirm the Redis report cache, private object storage, mail transport, `WEB_URL` and persistent application secret are configured. The secret protects stored calendar addresses and exported files.
3. On Cloud, set `DEPLOYMENT_TYPE=cloud` and grant the plan with `TIME_TRACKING_ENTITLED=1`. Self-managed 1.14 defaults to available. Instance administrators can disable intake in General settings. Workspace admins configure rounding, calendar access and fallback review. Project admins enable individual projects.
4. For customer-hosted calendars, operators can configure comma-separated `CALENDAR_ALLOWED_HOSTS` and `CALENDAR_ALLOWED_NETWORKS`. Reserve infrastructure CIDRs with `CALENDAR_INFRASTRUCTURE_NETWORKS`. Verify each intended host with the operator before granting access. Set `XERO_ACCOUNT_CODE`, `XERO_TAX_TYPE` and `XERO_TERMS_DAYS` for the target tenant before testing draft import.
5. Target dogfood on January 25, partner beta and self-managed RC on February 22, and GA and self-managed 1.14 on April 12, 2027. Require deployment-specific acceptance evidence before advancing.
6. For rollback set `TIME_TRACKING_ENABLED=0` on API and workers, or disable intake in instance settings. Disable calendar sync at workspace level if needed. Keep the schema, history, existing sheets, encryption secret and sent files intact.

## Local evidence and acceptance gates

The local test environment uses Docker PostgreSQL and Valkey. The client toolchain used Node 22.22.0 and pnpm 11.10.0. Both web date tests and all 27 service tests passed. Locale parity, the 56-task pnpm check, web and admin production builds, Ruff, and uv lock validation passed. Django applied the complete migration chain to the disposable database and reported no model drift. The implementation uses a shared typed HTTP client and domain-specific request helpers. Workspace rows serialize writes, including approvals, exports and deletion. Cross-workspace timer switches lock workspaces in UUID order after locking the owner. Report requests use an access-scoped Redis lock independently.

| Gate | Evidence and remaining acceptance work |
|---|---|
| SC-001 | Automated tests exercise item, cell and chip recording. No timed participant trials were available. |
| SC-002 | The batch test passed for 15 approvals plus one stale result, and PostgreSQL race tests cover approval against changes and lifecycle operations. The 24-hour approval median needs real usage. |
| SC-003 | Run `docker compose -f docker-compose-test.yml run --rm api-tests pytest -s plane/tests/load/time_reports.py` on a disposable database. PostgreSQL selected a parallel sequential scan for a single-workspace week covering the entire entry table. The first three-preset run saw 3 cold opens out of 180, 98.33% reuse and 17.45 ms p95. This is a sequential service measurement with equivalent access, excluding network and browser time. |
| SC-004 | Local tests checked one approved billable hour and 30 nonbillable minutes. With a 120 project override and 60 hourly cost, the billing and draft writers produced 120.00 and payout produced 90.00. Tests also covered zero and missing inputs, currency rounding, send versus reopen, and stale files. Xero tenant import, actual mail delivery and deployment storage validation require operator-provided test infrastructure. |
| SC-005 | Local tests cover guest and proxy limits, billing revocation, report sharing, disabled calendar access and private event text. Provider examples are synthetic ICS data. Live provider and deployment-specific access reviews remain outstanding. |
| SC-006 | No beta participants or hosted Cloud and self-managed release environments were supplied. The unaided mixed-week completion rate is unmeasured. |

Local tests and configuration simulations do not authorize rollout. Record the outstanding live results separately for each deployment before release.

### Test execution notes

- Docker feature runs passed 50 tests with self-managed defaults and again with `DEPLOYMENT_TYPE=cloud TIME_TRACKING_ENTITLED=1`. Tests exercise disabled Cloud entitlement as well. This simulates configuration locally.
- The full Django run used separate execution for `test_deploy_board_identity_readonly_app.py` because its dynamically generated parametrization IDs differed between pytest workers. That file passed 18 tests. The remaining parallel run passed 1,733 tests with four failures in `test_authentication.py`. A serial run with isolated Redis passed all 43 authentication tests, including the four failures.
- The first built-in plus saved-definition load run took 10.44 seconds across 240 opens. The four cold opens took 1.54–2.11 seconds, with an overall p95 of 21.12 ms. Filter options were subsequently changed to reuse visible aggregates instead of scanning the entry table separately for projects and people.
- The expanded self-managed suite passed 53 tests. All three load and report checks passed after the filter change. With two million entries and 60 leads sharing equivalent access, 240 sequential service opens took 9.61 seconds. Four cold opens took 1.45–1.80 seconds. Overall reuse was 98.33%, median latency was 12.98 ms and p95 was 22.66 ms. Two cold opens exceeded 1.5 seconds. This run does not measure concurrent browser traffic.
