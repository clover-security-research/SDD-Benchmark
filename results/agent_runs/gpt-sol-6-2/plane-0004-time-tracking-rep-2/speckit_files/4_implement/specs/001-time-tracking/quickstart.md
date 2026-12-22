# Time Tracking Validation

Run after implementation. Use the repository-pinned Node/pnpm and uv versions, Docker Compose, and a local PostgreSQL/Redis/worker stack. Use a test workspace and test feeds.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Open the web app on port 3000. Create two enabled projects with different leads and one disabled project. Seed open, closed and archived work items and accounts for a guest, contributor, project admin, billing manager, contractor and workspace admin. Give two reviewers equivalent access and one reviewer different access. Use two browsers for the same contributor. For calendar tests prepare controlled public and workspace-permitted private feeds with timed busy, free, all-day and recurring events.

## Automated checks

From the repository root run these after the feature tests are present.

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract
pnpm check
pnpm --filter=@plane/services test
pnpm --filter=@plane/i18n sync:check
```

Cover duration normalization, role matrix, scope, application and public API contracts, rollback, notification retries, and transactional races against PostgreSQL. Check migration graph and generated lockfile through the existing migration-check workflow.

## End-to-end scenarios

| Scenario | Expected outcome |
|---|---|
| Guest logs `1.5` on an archived enabled item. Start a timer from each browser, then test a blocked stop and repeat via integration. | Time tab shows 90 minutes. Only the latest successful timer runs; prior time saves once. Blocked changes preserve elapsed time. Disabled public creation returns the documented 400. |
| Add an empty row by each reference form and reload. Add a 60-minute grid entry over a 30-minute manual entry, then clear the grid. Import a CSV containing an unavailable item. | One durable row, 90 minutes before clear, 30 minutes after, and row-level CSV rejection with no writes. |
| Submit a cross-project week and a zero-hour week. Verify in-app/email routing. Edit one reviewed week before bulk approval. Attempt entry mutation and item deletion on an approved week, reopen an unsent one, and reject/resubmit another. | Correct lead or fallback, stale review outcome per week, activity preserved, deletion and mutation blocked until eligible reopen, routing recomputed after rejection. |
| Sync sample feeds, repeat conversion, fail ten times, manually recover, disconnect and try the private feed from self-managed. | Only eligible events and distinct occurrences appear. One entry per conversion, safe diagnostic, pause and notification, successful retry resumes, pending suggestions disappear on disconnect, entry remains. |
| Open shared reports under equal, different and revoked scopes. Add rate override and missing/mixed-currency cases. | Equal scope sees identical recent results, changes to access take immediate effect, unauthorized fields are absent, finance sees date-effective and incomplete amounts separately by currency. |
| Generate standard, Xero and payout exports for a month with approved and open time. Reopen a source before dispatch, regenerate, mark the replacement sent and attempt reopening. | Only eligible approved rows reconcile to priced amounts, currency partitions are correct, Xero draft import reconciles, stale dispatch fails, and sent records block reopen. |
| Load a workspace with two million representative entries and open a shared report with 60 concurrent viewers. Measure cold and warm opens. | Visible p95 under 1.5 seconds and no cross-scope reuse. Pilot Monday reuse exceeds 80%. |

Evaluate SC-001 and SC-003 using guided usability sessions and pilot telemetry. Verify SC-006 on both release environments using the complete journey above. Use the [API contract](contracts/api.md), [web contract](contracts/web.md), and [data model](data-model.md) for field and permission expectations.

## Implementation verification

- Prepared the local Docker stack and the isolated PostgreSQL test stack. The web and instance API returned HTTP 200, Redis returned PONG, and Celery answered its inspect ping. Used Node 22.22.0, pnpm 11.10.0, Python 3.12 and uv 0.12.21.
- Configured the Cloud rollout through deployment-provided workspace cohorts. With `TIME_TRACKING_CLOUD=1`, the comma-separated `TIME_TRACKING_DOGFOOD_WORKSPACES`, `TIME_TRACKING_BETA_WORKSPACES` and `TIME_TRACKING_GA_WORKSPACES` apply on their respective spec dates. The GA cohort represents plan-eligible workspaces. Self-managed deployments use the instance switch, which defaults on.
- Passed a local Chromium smoke journey for manual entry, timer stop and save from a second browser context, weekly submission, approval and running a report. Grid saves retained keyboard focus. The CSV dialog focused its file input and restored focus when closed with Escape.
- Passed 666 unit tests, 1,085 API contract tests, and a final 50-test feature run. Web and admin production builds, repository checks, locale sync and the migration lockfile check passed.
- Exercised a real local Compose private-network HTTP feed. Fetching the unconfigured destination failed, and adding its exact hostname to the workspace policy allowed the fetch. The browser connected to the configured feed, converted the event, and retained the resulting entry after disconnect.
- Generated and downloaded private standard and Xero CSVs through the local worker. Marking the export sent blocked reopening its source week. The local Compose run required the object storage endpoint in `apps/api/.env` to use the container address `http://plane-minio:9000`.
- Benchmarked the report service against local PostgreSQL and Redis with two million entries over 24 weeks, eight projects, 480 work items and 60 simultaneous viewers with the same effective scope. The original raw hours query gave 3.206 s cold and 0.626 s warm p95. The transactional daily projection reduced its PostgreSQL execution time from 3,627 ms to 160 ms. The finance fixture used effective bill and cost rates in EUR and USD.

| Report service | Cold p95 | Warm p95 |
|---|---:|---:|
| Hours by project | 0.925 s | 0.661 s |
| Saved profitability | 1.348 s | 0.331 s |

The benchmark measured service time on the local stack. Browser-rendered report latency and pilot Monday reuse require deployment measurements. Xero output was reconciled locally against the priced snapshot and the US customer invoice format. Live Xero draft import, guided participant measurements and Cloud and self-managed 1.14 design-partner validation remain pending.
