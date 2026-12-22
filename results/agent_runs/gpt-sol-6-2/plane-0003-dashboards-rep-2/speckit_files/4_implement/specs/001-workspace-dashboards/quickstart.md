# Dashboard Validation Quickstart

Run these scenarios after implementation with the repository-pinned Node, pnpm and uv versions, Docker Compose, local SMTP capture and a controlled HTTP JSON fixture. Use a self-managed test instance for internal destinations. Configure the local API, worker, scheduler and mail settings per the repository setup guide.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d
pnpm dev
```

Open web on port 3000 and Space on 3002. Enable Dashboards for a fixture workspace. Create an owner in projects A and B, an editor in A, a guest in B, a viewer in neither, and an administrator with no dashboard grant. Seed distinct work items, estimates, groups and restricted labels in both projects.

| Scenario | Procedure and expected result |
| --- | --- |
| Build and co-edit | Create privately, configure each widget kind, move/resize and reopen. Confirm owner-based choices for both editors, concurrent edits return a conflict, overflow is rejected, and manage-only admins can transfer without viewing data. |
| Scope and reuse | Open as owner then guest and reverse the order. Compare widgets, CSV, PNG, table and drill-in before and after background refresh. Remove guest project access and confirm empty results on the next request. Check presentation after five minutes and duplicate as guest with private settings and eligible projects. |
| Digest | Schedule weekly at 08:00 Europe/Warsaw. Use controlled time for both DST transitions and a missing monthly day. Verify one snapshot across recipients, PNGs, inline values and CSVs, Send now without recurrence movement, unsubscribe suppression and retry without completed-recipient resends. Remove owner access and verify pause. |
| Publication | Warm the page, embed and downloads. Check aggregate-only output. Rotate, disable and expire, exercising old page, embed and widget URLs each time. Disable instance/workspace policy and verify warmed responses are revoked. |
| External metric | Save an allowed fixture credential, retain it on edit and duplicate the widget. Exercise success then timeout, oversized or invalid JSON and verify last good value and audience-specific diagnostics. Confirm workspace allowlist isolation, rejection of prohibited destinations and removal from all delivery surfaces while disabled. |
| Operator signals | Verify activity entries, viewer and embed counts, sharing rate, digest trigger and recipient counts, widget timing/reuse, refresh duration and external source metrics. Inspect logs and exported data for credential disclosure. |

Run the repository checks and test suites from the root.

```sh
pnpm check
pnpm --filter=@plane/i18n sync:check
pnpm --filter=@plane/services test
pnpm --filter=@plane/blocks test
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard
```

In a production-like environment, seed 20,000 recently opened dashboards and drive 300 concurrent readers through a Monday 09:00 mix of equivalent and different scopes on 12-widget dashboards. Measure dashboard p95 <800 ms, prepared reuse ≥90% among eligible requests, refresh completion <5 minutes, warm embed p95 <300 ms with no dashboard row lookup, and mail handoff within two minutes. The refresh throughput floor is about 67 dashboards per second. Include role changes and warmed artifacts in the acceptance run. Track independent sidebar-to-workflow completion for design partners against the 90% target.

See [data model](data-model.md), [API](contracts/api.md) and [UI](contracts/ui.md) for expected state and response details.

## Implementation verification on 2026-12-08

The local run used PostgreSQL 16, Redis 7, Node 22.22.0, Chromium, and a Celery worker with a local SMTP capture listener. The runner had one CPU of quota. Browser verification exercised a signed-in dashboard, a keyboard resize saved through the layout API, an anonymous embed, and revocation after publication was disabled.

| Criterion | Result |
| --- | --- |
| SC-001 | A 12-widget dashboard served 300 warmed requests with 10 concurrent callers across two different scopes. p95 was 579 ms and all 3,600 widget lookups reused prepared results. The 300-concurrent-viewer deployment run remains open. |
| SC-002 | The first local run completed in 379 seconds. After batched prefetch and cache changes, the 20,000 active one-widget fixtures refreshed in 167 seconds using four in-process workers. This run exercised PostgreSQL and Redis directly. |
| SC-003 | The 25-request warm embed sample measured 17 ms p95. The migrated PostgreSQL contract test captured SQL and verified that a warm embed did not query the dashboard table. |
| SC-004 | A scheduled occurrence handed off one snapshot to two recipients through Celery and local SMTP in 0.99 seconds after the due scan was queued. Production mail throughput remains open. |
| SC-005 | Contract tests covered cross-role view access, warm scope changes, CSV and PNG, drill-in, duplication, rotation, and policy revocation. The browser smoke test also verified embed revocation. |
| SC-006 | Pending the design-partner rollout beginning 2027-02-15. There were no design-partner participants in this implementation run. |

The locale parity check confirms matching keys across all 22 locales. New target copy is machine-translated and awaits native-speaker review. Placeholder and protected-term checks were run on the dashboard namespace. Chromium rendered the Japanese unavailable state at a 390 px viewport.

A controlled internal JSON fixture also verified source testing, protected credential persistence, last-good values after an invalid response, editor-only diagnostics, and workspace-scoped destination approval.
