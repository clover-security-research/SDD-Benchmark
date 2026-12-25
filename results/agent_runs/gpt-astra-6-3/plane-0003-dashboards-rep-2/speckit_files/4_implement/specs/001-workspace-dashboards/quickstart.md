# Validation guide

Run after implementation from repository root with Docker Compose, repository Node/pnpm, Python 3.12 and uv 0.12.21. Use disposable local data, a test SMTP inbox, the configured source encryption key and controlled HTTP fixtures. Configure the local API environment for these services before starting Compose.

```bash
./setup.sh
pnpm install --frozen-lockfile
(cd apps/api && uv sync --locked)
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open web on port 3000, admin on 3001 and Space on 3002. Confirm API on 8000 and worker and beat-worker running. Enable the workspace rollout gate in the test fixture. Use separate browser profiles for owner, editor, admin, member and guest. Follow [interfaces](contracts/interfaces.md) and [state rules](data-model.md).

1. Check disabled navigation and direct access, then enable an empty workspace. Confirm Analytics remains usable. Create projects A and B with 12 and 8 high-priority open items respectively, all overdue in one state with distinct creation dates. Give owner both and guest only A. Build EMEA Ops with high-or-higher by state, overdue number and oldest ten. Expect 20, 20 and ten sorted rows. Move, resize, save range and reopen. Check all five Plane kinds, estimates and cycle progress against project records.
2. Verify private admin cannot read, editor can add throughput but cannot share, specific viewer cannot edit. Switch to workspace. Warm in both orders and compare guest totals of 12 and owner totals of 20 with drill-ins, table, PNG and CSV. Change personal filters, present for five minutes and observe refresh without navigation. Remove guest project access and expect empty even on warm reads. Duplicate as guest and verify independent ownership and settings. Reject widget 25 and row limit 51 atomically.
3. Test a private fixture before and after self-managed approval. Follow approved redirect, check header masking and origin isolation, select numeric path and verify trend and copied source. Exercise timeout, excessive body, missing path, text value and denied redirect before and after success. Expect unavailable then stale and recovery. Check all intervals and instance disable.
4. Schedule Monday 08:00 Europe/Warsaw to member and external inboxes. Compare separate owner reports, PNGs and displayed table CSVs. Unsubscribe one and check manual and scheduled delivery. Verify self-only preview preserves next_due. Reject sixth schedule and 21st external address. Advance test clock through both DST transitions and a missing monthly date. Replay a due job and verify single dispatch. Remove owner, verify suspension and transfer to narrower scope.
5. Publish and inspect signed-out HTML, network payloads and all files for aggregate-only content. Frame in each supported host. Rotate page link, verify existing embed survives and advance 365 days to verify expiry. Test each public switch, disable/re-enable and delete with warm files. Retired URLs must return no data. Check activity and metrics against actual actions.
6. In staging run 300 concurrent browser sessions on 12-widget boards at Monday 09:00. Measure navigation to populated widgets and embed paint p95 below 800 and 300 ms respectively and ≥90% valid peak hits. Time a sweep of 20,000 recently opened boards including public-only openings, excluding older controls. Require completion within five minutes and scheduled dispatch within two minutes under load. Confirm ten-minute expiry and immediate edit invalidation. Observe five leads independently build, share and reopen. Require four to confirm weekly usefulness.

Run checks in another terminal. Tear down only the isolated test stack with volume removal.

```bash
pnpm --filter @plane/blocks test
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
docker compose -f docker-compose-local.yml down
```

Expect passing unit, API contract, integration, locale, formatting, lint and type checks. Include regression coverage for Analytics scope and concurrent limit enforcement.

## Implementation verification — 2026-12-25

The local rehearsal used disposable PostgreSQL, Valkey and RabbitMQ services from the test Compose project. No customer workspaces, external inboxes or real credentials were used.

- Applied the existing migration chain and dashboard migrations through 0127, then upgraded that database to 0128. Verified that a bulk issue deletion invalidated a warm result, a bulk membership departure suspended the owner, and disabling the workspace gate stopped access. Rolled back fixture data.
- Exercised the 12 + 8 regional report with both cache opening orders. The owner saw 20, the guest saw 12, and each displayed table had ten rows. Compared CSV counts and PNG signatures. Concurrent saves returned 200 and 409. Concurrent fifth and sixth schedules returned 201 and 400.
- Chromium exercised the editor with fixture responses. A keyboard move changed x from 0 to 1, the project selection survived the save request, and advancing the browser clock five minutes triggered another presentation read. Chromium loaded the production Space build with a controlled aggregate response and simulated parent documents at team.atlassian.net, www.notion.so and sites.google.com. Checked frame restrictions, no-store, no-referrer and redacted server paths. Live third-party accounts were not used.
- A disposable private HTTP server was denied before approval. After approval, redirect handling returned the numeric value 42 and masked the echoed credential. A disposable SMTP listener received separate messages for two addresses, different personal links and identical PNGs and displayed-row CSV. The automated tests also exercise suppression, idempotency, DST gaps and folds, missing dates and ambiguous handoffs.
- Docker pytest passed 1,727 tests with eight workers plus 18 tests in the deploy-board identity file run separately. That file generates random UUIDs at collection time, so xdist cannot collect matching IDs across workers. The separate run also repeated the dashboard and Analytics tests. The combined count is 1,745 distinct tests.
- All 56 pnpm checks and 392 Blocks tests passed, locale parity passed across 22 locales, and web, admin and Space built. The installed Node version was 22.20.0, below the repository's recommended 22.22.0 minimum.

### Local performance observations

One transaction on the migrated Docker database used 20 work items and 12 widgets, two each of Number, Table, Bar, Pie, Line and Donut. Fifty serial forced report calculations averaged 48.2 ms with a 60.1 ms p95. Fifty serial warm reads averaged 18.5 ms with a 29.1 ms p95. All 600 warm widget reads hit the cache. Measurements cover the report function only and exclude HTTP, browser paint, worker queues and commits.

At 67 boards per second, this local mean implies a lower bound of four concurrent refresh slots before queue and database contention. Start staging measurements with eight refresh slots and separately provision the HTTP and mail queues. Tune against measured sweep duration and dispatch lag. Deploy schema first, then workers and clients, then enable a pilot workspace. To roll back, turn off the gates before draining jobs and keep the schema in place.

### Outstanding release evidence

No staging deployment, Monday peak workload, live embedding accounts or five lead participants were available. The 300-browser latency and cache targets, 20,000-board sweep, peak dispatch lag and independent usability outcomes remain unverified. No acceptance outcome is inferred from the local measurements.
