# Validate time tracking after implementation

## Start Plane

From the repository root, use the project's Node/pnpm versions, Docker Compose, local object storage, an email capture inbox and the configured Django encryption secret. Start the local stack, including database, cache, API, worker and Beat, then start the web client.

```sh
./setup.sh
docker compose -f docker-compose-local.yml up -d --build
pnpm install --frozen-lockfile
pnpm dev
```

Open the web app on localhost:3000. The local API and workers send mail to the Mailpit inbox at http://localhost:8025. Enable the instance feature and two projects A and B. Create an independent lead for A, workspace admin, billing manager, hourly contractor, client guest and member with access only to A. Give the contractor access to both. Give the guest access to a closed item with a time estimate of 120 minutes. Configure a private test calendar through an authorized deployment route. Use separate browser profiles for author and reviewer.

## Acceptance runs

| Run | Steps and expected observations |
|---|---|
| Work item and timer | As guest enter 1h 30m on the closed item. See 90 logged, 30 remaining. Check 1.5 and 90m separately. Switch timers across browsers and replay a stop. Exactly one completed interval and one consistent header state result. Disable project and check HTTP 400 time_tracking_disabled on write. |
| Weekly grid | Paste the same item link, identifier and UUID. Reopen week and see one empty row. Add a 30-minute timer entry and set the cell to 90 twice. Inspect entries for one 60-minute adjustment. Try 20 and check the explanation. Import the same inaccessible reference by CSV and v1 resolution and confirm neither returns metadata. |
| Review | Prepare eight hours in A and two in B. Confirm A's lead, submit and inspect both notification channels. Open review, correct Tuesday, approve from stale view and expect 409. Refresh and approve. Race approval with a cross-week move, calendar conversion, import and admin write using separate DB connections. Verify final reviewed revision, minutes and audit agree. Check zero-hour fallback, self-review exclusion, tie routing and 15 mixed bulk selections. Try deleting the underlying item via individual and bulk paths. |
| Calendar | Publish a fixture with recurring busy, changed, cancelled, free and all-day occurrences across a timezone transition. Sync twice respecting cooldown, verify local days and convert one busy instance twice. Disconnect and check retained time. Exercise capped reads, disallowed redirects, sanitized errors, pause after ten failures and recovery with a corrected address. Repeat with deployment-authorized Exchange on self-managed. |
| Reports | Open the same saved report as finance and A-only member in both orders. Inspect HTTP payloads and shared sidebar, revoke project access, repeat with a warm cache. Verify scope and monetary fields on work item, report and download. Compare presets, label groups, zero-hour utilization and multicurrency totals against source minutes. |
| Month end | Use approved contractor entries of 60 billable minutes and 30 non-billable minutes at cost 40 per hour. Billing at 100 per hour yields 100; payout yields 60. Add submitted time, a client guest, a second currency and a mid-month rate change. Verify selection and amounts per the file contract. Test missing-rate refusal, expired download and revoked finance role. Reopen after generation, reapprove and verify the old file cannot be sent. Generate anew, mark sent and verify reopen identifies the blocking export. Trial-import Xero CSV in a test organisation. |
| Performance and rollout | Seed two million dated entries across projects and run 60 concurrent leads against equivalent Monday definitions with cold then warm cache. Record navigation-to-render p50/p95, reuse ratio and aggregate equality; require p95 under 1.5 seconds and over 80% Monday reuse. Time guest/item, grid and matched-meeting beta trials separately (median under ten seconds each). Measure median approval turnaround under 24 hours. Run log-to-approval trials on Cloud beta and self-managed RC. |

## Automated checks

Run unit and contract tests in the isolated backend stack. Use repository checks for the client and translation keys. For race cases use transaction-enabled pytest tests, independent connections and synchronization barriers. Include DST/ISO-year boundaries, archival visibility, admin impersonation rules, retries, and role changes between export request and download.

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit plane/tests/contract
docker compose -f docker-compose-test.yml down -v
pnpm --filter=@plane/i18n sync:check
pnpm check
```

Compare responses with the [interface contracts](contracts/time-tracking.md) and reconcile approved and exported minutes against the [data model](data-model.md).

## Implementation validation

The following measurements used synthetic local Plane accounts, PostgreSQL, Redis, and the production web build. External acceptance requires a design partner, deployed instances, a published Exchange calendar, and an authorized Xero test organization.

| Criterion | Observed result |
|---|---|
| SC-001 | Client tests exercise item-related timer state, grid reconciliation and matched calendar conversion. The three human beta medians remain unmeasured. |
| SC-002 | PostgreSQL tests reconcile entries, repeated cell edits, CSV imports, timer stops and conversion receipts. Six separate-connection races cover submission corrections, imports, admin changes, timers, calendar conversion and deletion against approval. |
| SC-003 | A 15-sheet bulk review returns an individual outcome for every sheet. Approvals record reviewer, timestamp, generation and reviewed revision. Submission-to-approval latency is instrumented. A representative median requires real review traffic. |
| SC-004 | The service benchmark used 2,000,000 entries across 52 weeks and 60 simultaneously released lead accounts. Cold p50/p95 were 1.093/1.323 seconds, with 59 of 60 requests reusing results. Warm p50/p95 were 0.514/0.606 seconds with 60 of 60 reusing results. All leads received identical figures. PostgreSQL used a workspace/date bitmap index scan followed by a hash aggregate over 38,520 rows. EXPLAIN ANALYZE measured 27.688 ms. |
| SC-005 | Contract tests cover guest restrictions, project revocation, finance-role changes and expired links. The approved contractor fixture produces a 100 USD invoice for 60 billable minutes and a 60 USD payout for all 90 minutes. CSV tests verify Xero headers, mapped fields, quantity, dates and amount. A Xero organization import still requires external access. |
| SC-006 | Local session and token clients exercise ledger-to-approval workflows. Controlled ICS fixtures exercise a deployment-allowed calendar destination and recurring meetings across DST. Cloud beta and self-managed 1.14 RC design-partner runs with an actual Exchange calendar remain outstanding. |

To repeat the service benchmark in a disposable database, run this command from `apps/api` with a working PostgreSQL connection and Redis cache. It creates a new workspace and prints its slug, SQL plan, latency percentiles and reuse ratios.

```sh
uv run python manage.py shell -c 'from plane.tests.performance.time_reports import benchmark; benchmark()'
```

### End-to-end and browser measurements

- The local self-managed stack delivered reviewer email to Mailpit and created the in-app notification. The synthetic contractor corrected a submitted entry, and the lead approved all 90 minutes. Automatic submission-to-approval took 1.25 seconds in this run. SC-003's design-partner median still requires human reviewers.
- The Celery worker wrote billing, payout and Xero files to private MinIO storage and emailed the requester. Authenticated downloads reconciled to 100 USD for billing, 60 USD for payout and 100 USD for the Xero invoice.
- The built app opened a project-hours report in 60 independent, authenticated Chromium sessions against a two-million-entry workspace. A single-process Django development server measured cold p95 at 6.224 seconds. After combining the definition and result requests, the production build with 12 Gunicorn workers measured cold p50/p95 at **0.910/1.186 seconds** and warm p50/p95 at **0.367/0.510 seconds**. All 60 sessions rendered identical totals. The timer ran from the in-app navigation click through paint. The harness reused the local instance-configuration response during session setup. Report, identity and permission requests used the real API.
- The saved utilization report rendered identical totals for all 60 browser sessions. Navigation-to-paint p50/p95 measured **1.037/1.216 seconds cold** and **0.284/0.407 seconds warm**.
- Running the checked-in service benchmark against a fresh two-million-entry workspace reproduced 98.3% cold reuse and 100% warm reuse. Cold p50/p95 were 1.045/1.314 seconds and warm p50/p95 were 0.282/0.346 seconds. The workspace/date index scan and 60-group aggregate took 31.937 ms.

A synthetic guest completed five browser trials on each recording path. Median interaction-to-confirmation was **0.383 s** for a work-item entry, **0.416 s** for a grid adjustment, and **0.870 s** for converting a matched meeting. The calendar worker fetched five real ICS occurrences from a local HTTP fixture explicitly allowed by the deployment and workspace. The guest submitted 200 minutes across two projects and corrected a cell after submission. The independent lead approved 210 minutes, comprising 75 manual, 75 calendar and 60 timesheet minutes. The automated review interval was 0.202 seconds. These automated timings exclude human decision and typing time.

The repository build passed all 15 tasks and the repository checks passed all 56 tasks. The web production build, type check and six client tests also passed on Node 22.22.0. All 22 locales matched the 3,981 English keys. The serial Docker unit/contract run passed 1,755 tests and exposed a workspace-member response regression. After restoring the default projection, all 62 focused backend tests passed, including the original regression and the admin-only finance projection. A parallel full-suite rerun stopped during collection because an unrelated public-board test generates different case IDs per worker.
