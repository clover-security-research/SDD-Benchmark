# Validate workspace dashboards

Run after implementation in a disposable checkout with Docker Compose, repository Node and pnpm versions, local test SMTP capture, controlled HTTP fixtures and a proxy configured for Space. Use a test clock for calendar boundaries. From the repository root on first setup run

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Check API on 8000, web on 3000, admin on 3001 and Space on 3002. Verify migrations, worker and beat-worker are healthy. Enable a test workspace and leave a second disabled. Use the public proxy origin for anonymous checks. In another terminal run

```sh
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v
pnpm --filter @plane/blocks test
pnpm --filter web check:types
pnpm --filter space check:types
pnpm --filter @plane/i18n sync:check
pnpm check
```

Expect passing policy, calculation, scheduling, transport, serialization and UI tests. Compare responses with [contracts](contracts/api.md) and stored transitions with [data model](data-model.md).

## Functional acceptance

1. Give an owner projects A and B, editor A only, two guests one project each and an unrelated admin. Seed A with two high open items, B with one urgent completed item and one low open item. Make one A item overdue and restrict guest A to their single authored high item. Build EMEA Ops with high-or-higher state bars, overdue number and oldest ten open table. Expect bars 2 open and 1 completed, overdue 1. Editor can select both projects, add completed throughput and resize. Reload both accounts. Verify private admin cannot read and editor cannot share.
2. Share with guests. Run owner then guests and reverse order with warm caches. Expect one visible qualifying item per guest. Compare chart, drill, table, CSV and PNG. Change personal priority, present for five minutes and verify isolation. Remove project access and expect empty immediately. Duplicate as guest and verify independent private ownership and restricted results. Reject cross-workspace IDs and limits 25, 51, 6 and 21 atomically.
3. Test an internal fixture before and after self-managed approval. Select a numeric field, change path and duplicate without revealing the retained header. Check permitted and blocked redirects, changed origin, approval removal, missing field, oversized body and timeout. Verify unavailable before success, stale after failure and recovery on next interval. Disable external metrics and verify requests stop.
4. Schedule Monday 08:00 Europe/Warsaw for three active members and one external mailbox. Advance through due minute twice. Inspect four separate messages within two minutes, identical owner totals, inline values, light images and displayed table CSVs. Unsubscribe one signed out and send now as editor. Expect three messages and unchanged next due. Repeat with duplicates, inactive members, DST gaps/folds and monthly day 31.
5. Publish and open both formats signed out. Inspect HTML, network, files and tooltips for zero restricted fields. Verify table count only. Rotate and replay old page actions while embed still works. Check altered, expired and unrelated widget requests. Disable at each level after warming, expect next request denied and old codes unusable after re-enable.
6. Transfer to A-only owner and verify choices, public and mail totals shrink. Deactivate owner and confirm suspension. Delete with pending jobs and confirm no further access, refresh or sends. Check audit events, counters and sender settings.

## Release measurements

Use a staging load driver with browser timing and worker telemetry. During Monday 09:00 replay 300 concurrent readers across mixed scopes on 12-widget reports. Measure navigation through last painted widget, p95 under 800 ms, and valid hits divided by widget lookups ≥90%. Time embed navigation to render separately, p95 under 300 ms. Seed 20,000 distinct dashboards opened within seven days and an older control. Time one Beat scan through final completion within five minutes, excluding the control. Repeat during delivery load and verify each subscribed mailbox receives exactly one message within 120 seconds. Record fixture sizes, worker concurrency, cache state and latency distributions. Require zero unauthorized results and immediate revocation throughout.

Observe five first-time builders without coaching. At least four must independently create a two-project chart, invite an editor, schedule a report and explain the external recipient's visibility.

## Local validation record, 2026-12-24

Used local PostgreSQL and Redis, migrated Django, controlled HTTP responses and Django's in-memory mail outbox. The test workspace has an owner, administrator, editor and guest, with a second workspace for isolation. Ran the dashboard pytest suite, migration drift and Django system checks, web and Space component tests, app builds, locale synchronization and Caddy configuration adaptation. A Chromium check against production Space and local Django loaded both signed-out routes with 12 number widgets, no private controls, no browser exceptions and private no-store responses. The page denied framing and the embed allowed it. This check used the Space prefix directly. Confluence, Notion and Google Sites remain unverified.

| Gate | Evidence and outstanding work |
| --- | --- |
| SC-01 | Reader and cache contracts tested locally. The 300-reader staging matrix and reuse and paint measurements remain outstanding. |
| SC-02 | Seven-day inclusion boundary and embed rendering checked. No 20,000-report worker run or staging embed p95 recorded. |
| SC-03 | Local outbox exercises individual handoff, duplicate suppression, unsubscribe and schedule boundaries. Delivery under concurrent staging load and the two-minute deadline remain unmeasured. |
| SC-04 | Local tests cover mixed permissions, concurrent revision conflicts, mid-read revocation, anonymous files, rotation, expiry and suspension. Repeat the complete two-project scenario in both orders through the deployed proxy before rollout. |
| SC-05 | Zero participants available. No usability score recorded. Require four successful independent sessions out of five. |

Keep rollout disabled until acceptance. No dashboards are seeded by the migrations. The three help guides are in docs/dashboards. The planned milestones are design-partner Cloud beta by 2027-02-15, all Cloud plans on 2027-03-29 and self-managed 1.13 in April 2027. For rollback, disable workspace availability, verify queued deliveries and source refreshes cannot proceed, and check that old publication grants stay revoked after re-enabling. Definitions must survive. Local tests cover retained widgets and publication revocation. Repeat with live queues before release.

### Additional local checks

- 30 dashboard API tests passed together. Five web and Space render tests passed. The shared Blocks run initially had four failures. Each affected file passed with one worker and a longer timeout, covering 116 tests on rerun.
- Temporary Chromium component harnesses used simulated API responses to exercise two-project widget creation, keyboard layout changes with failure and reload, delayed responses, filter reset, explicit defaults, a simulated presentation timer, numeric field selection, required schedule fields, self-only preview and manual request IDs. These checks supplement the committed render tests. They do not exercise a live signed-in session.
- Compared light browser and server PNG output for bar, line, pie and donut fixtures. All rendered at 1080 pixels wide. The server uses compact horizontal bars. Public page and embed reloads retained the anonymous visitor cookie without forwarding account credentials.
- Node 22.20.0 emitted engine warnings. The repository requests at least 22.22.0. Web, Space and admin production builds succeeded. Full repository CI and external acceptance remain outstanding.
