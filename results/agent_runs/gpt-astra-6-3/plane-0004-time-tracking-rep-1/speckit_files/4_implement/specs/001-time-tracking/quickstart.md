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

### Local implementation evidence, 2026-12-24

The local run used PostgreSQL 16 and Redis 7 in isolated containers, Python 3.12 through the repository-pinned uv, pnpm 11.10.0 and Node 22.20.0. React Router warned that it expects Node 22.22.0 or later. Migrations 0126–0129 applied to a fresh database. Django system checks and the migration drift check passed. The API suite used a separate copy of the migrated database so the PostgreSQL triggers were active.

- Run the feature suite with `cd apps/api && uv run pytest plane/tests/time_tracking` against an isolated PostgreSQL and Redis configuration. Concurrency cases need separate transactions. Avoid simultaneous pytest processes sharing the same test database. A trial with overlapping teardown and setup produced a duplicate auth permission during post-migrate. Independent databases resolved it.
- Run the opt-in server benchmark with `TIME_LOAD_TEST=1 uv run pytest -s plane/tests/time_tracking/test_report_load.py`. It inserted two million half-hour entries in one project and one week. Across 60 distinct project administrators opening each report sequentially on a simulated Monday, Redis served 118 of 120 opens (98.3%). Preset and saved cold calls took 2.300 s and 2.320 s. Their respective p95 times including context creation were 0.022 s and 0.027 s. Both cold calls exceeded 1.5 s.
- The services suite passed 28 tests. The migrated API suite passed 66 tests and the opt-in load test passed separately. The locale check found parity across all 22 locales for 31 new navigation and control strings. Some prompts, hints, export fields and report controls still use English. The calendar parser tests exercise generated examples of provider formats. No real subscriber credentials or production feed captures were used.
- The rollback test exercises `TIME_TRACKING_AVAILABLE=0` and checks that new entries are refused, old entries remain readable and the scheduler exits. Approved time and sent data have database protection independent of this switch.

### Deployment decisions

The deployment switch above supplies the plan availability ceiling. The instance toggle cannot override a disabled ceiling. No cloud billing plan adapter is present in this checkout. Time data defaults to disabled at project level. The workspace row coordinates settlement and concurrent cache fills. Export bytes are stored in a private PostgreSQL binary column with a checksum and immutable sent records. Capacity planning must include those bytes in database backups. Xero mapping fields are supplied for each export and preserved in its snapshot.

Calendar sync requires a separate Celery worker consuming the `time-calendar` queue with bounded resources, a deployment-provided Fernet key in `TIME_CALENDAR_KEY` and network egress isolation. Configure `TIME_DENIED_CIDRS` for platform and tenant exclusions. Private routing additionally requires `TIME_ISOLATED_WORKSPACE`, deployment-controlled `TIME_ISOLATED_CIDRS` and a matching workspace host or network authorization. Do not enable private routing on shared workers.

### Outstanding release checks

- T064 has matching locale keys. Remaining English prompts and controls need localization and native-speaker review before release.
- T065 passed the local SC-03 and reuse thresholds. Headless Chromium rendered the report component with Django test authentication and Redis for 60 distinct project administrators per report within five minutes. On a simulated Monday, 118 of 120 opens hit cache. Preset submission to painted total measured 117 ms p95 and 5475 ms cold. Saved report mount to painted total measured 210 ms p95 and 1729 ms cold. Both displayed 1,000,000 hours. Repeat with production data distribution and workspace navigation before rollout. The isolated component harness excluded login and workspace startup and used one work item in one week.
- T066 requires Cloud and self-managed 1.14 acceptance environments, a configured Xero sandbox, real provider compatibility checks, end-to-end notification delivery, private worker isolation verification and a pilot cohort. No pilot completion rate, decision latency, reviewer comprehension or external reconciliation result is claimed. Verify all SC-01–06 gates before release.
