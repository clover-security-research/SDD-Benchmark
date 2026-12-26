# Quickstart validation guide

Run after implementation in a disposable checkout with Docker Compose, Node 22.22+, the repository pnpm version and local SMTP capture. Use the API base on port 8000 for direct HTTP checks. Use the normal CE proxy and HTTPS for anonymous root routes and real wiki iframe checks. Configure the instance SMTP connection to the capture service and confirm API workers can reach it.

```bash
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Wait for migrations, the API, worker and beat-worker. Enable Dashboards in the test workspace. Enable instance external widgets and public dashboards, and allow public dashboards in workspace settings. Create two projects, an owner with access to both, a member editor and a guest with access only to project A. Seed three overdue open items in A and seven in B. Use an additional workspace admin outside the board and a capture mailbox for an external address.

| Exercise | Expected observations |
| --- | --- |
| Create private EMEA Ops, add an overdue Number, high-priority chart, state chart and ten-oldest-open Table. Move/resize, save, reopen. Grant edit rights, then specific guest viewing. Try direct links and listings as each user. | Saved layout/filters persist. Editor can select either owner project. Uninvited admin can administer sharing but cannot read board contents. Concurrent saves detect conflicts. Widget 25 and row limit 51 fail atomically. |
| Warm the overdue count as owner, then open as guest, inspect rows, drill a bucket and download CSV/PNG. Change session assignee filter, present full screen and wait five minutes. Revoke the guest grant and repeat direct requests. | Owner sees ten, guest sees three A items on cold and warm loads. Another browser keeps its own filters. Refresh uses current access and revoked reads/downloads fail. Empty intersections yield empty shapes or zero. |
| Approve a controlled internal JSON fixture on self-managed. Test, select numeric field, set unit and five-minute cadence. Duplicate as guest. Change unit retaining the masked header, then change origin. Stop the fixture or return a missing numeric field. | Original and copy work independently, with separate history and no inherited grants/digests/publication. Header stays masked and usable only at the approved origin. First failure shows unavailable, subsequent failure preserves last good value with a stale badge. Only editors see redacted diagnostics. Remove approval and disable external widgets; next fetch obeys policy and disabled readings disappear. |
| Configure Warsaw Monday 08:00 with one member and one external recipient, including a duplicate address. Advance a test clock across the occurrence. Inspect raw messages and attachments, unsubscribe one recipient, click Send now. | Two separate messages contain identical owner figures, all widget PNGs, inline numbers, and exact displayed table columns/rows. Each has its own unsubscribe URL. Only one message follows Send now. Verify five-digest/20-external limits. Exercise repeated/skipped DST minutes and month day 31 with scheduler unit fixtures. |
| Publish, load page, iframe and every widget action without a session. Embed in Confluence, Notion and Google Sites. Rotate links, issue fresh embed code, simulate day 365, then disable sharing. Repeat with workspace/instance gates, transfer, widget removal and board deletion. | Published Table exposes only its displayed count. Inspect HTML, headers, series, CSV and PNG for row data, identifying labels, source settings and diagnostics. Expired/retired URLs and downloads fail on the next request, including warm visits. Owner scope changes recompute figures. Fresh code preserves still-valid embeds of the same generation. |
| In staging, seed 20,000 active boards and inactive controls. Warm saved-filter owner views. Drive a 300-client 12-widget workload across distinct authorized sessions for the Monday peak, plus repeated anonymous embeds. Run the scheduled refresh and timed digest deliveries under load. | Capture end-to-end load timings, hit/miss counts, SQL traces on warm embed requests, refresh start/end and scheduled-to-send lag. Require SC-001–004 budgets in the plan, zero cross-scope rows or post-withdrawal disclosures, and no per-visit persistent lookup on warm embeds. Check activity and telemetry for each FR-034 event. |

Run automated checks from the repository root. These commands exercise the implementation when present.

```bash
pnpm check
pnpm --filter=@plane/i18n sync:check
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract
```

Include unit coverage for bounds, copying protected settings, scoped keys, calendar resolution and audience-specific serialization. Use HTTP contract tests for stale-cache reads, all publication actions, and authorization on each mutation; use mail capture for MIME and delivery assertions. Exercise the grid controls, per-tab overrides and presenter timer with fake timers in the frontend suite. Record build, fixture sizes, worker concurrency and percentile distributions with acceptance results.

See the [HTTP and UI contracts](contracts/dashboard-api.md) for routes and the [data model](data-model.md) for limits and transitions.

## Implementation validation, 2026-12-26

The disposable Docker environment used PostgreSQL, Redis, RabbitMQ, a capture SMTP server and the CE proxy. The reporting fixture contained three overdue EMEA work items, seven overdue APAC work items and a twelve-widget board spanning both projects. The 300 distinct authenticated sessions alternated full and EMEA-only project access. The refresh fixture contained 20,000 recently opened boards and one inactive control. One active board had twelve widgets and the other 19,999 had one each.

| Acceptance exercise | Local result |
| --- | --- |
| Build and correctness | All 15 frontend build targets, all 56 repository check targets, i18n key sync and seven dashboard Vitest checks passed. The production API image imported Pillow 12.2.0. Django applied migrations 0126–0128 and reported no pending model changes. |
| API tests | The Docker unit suite passed 653 tests. The full contract run covered 1,092 cases. The file that generates a UUID during collection ran separately because its parameter IDs differ across pytest-xdist workers. All sixteen dashboard contract cases were also run separately. A time-sensitive CSV assertion was corrected to inspect parsed cells, and its contract file passed again on a fresh database. |
| SC-001, signed-in HTTP | The production Gunicorn/Uvicorn entrypoint ran sixteen workers with four synchronous dashboard request slots each. During simultaneous refresh and delivery, all 3,300 requests returned the correct owner-like or guest-like counts. The initial 300 requests on the running service measured p50 174 ms and p95 398 ms. The next 3,000 measured p50 205 ms and p95 548 ms (target 800 ms). In a separate run immediately after starting the processes, first requests measured p95 1,738 ms. These measurements cover the combined metadata and results endpoint and exclude browser hydration and paint. |
| Result reuse and compute | The instrumented eleven-wave run read 39,600 widget results. The run with initial widget misses reused 39,456 (99.64%). The fully prewarmed run reused all 39,600. Five distinct cold widget computations took 23–35 ms (p50 27 ms, nearest-rank p95 35 ms). The sample reflects the small fixture. |
| SC-002, refresh | After removing 20,023 widget cache keys, the dispatcher sent 625 shards through RabbitMQ. The default four-process refresh pool completed all 20,000 active boards in 13.87 s (1,442 boards/s) during the HTTP and email workloads. The limit is five minutes. |
| SC-003, anonymous embed | The 300 concurrent requests measured 88 ms p50 and 200 ms p95 against the 300 ms limit. The warm anonymous HTTP contract asserts zero SQL queries. |
| SC-004, scheduled delivery | The reserved two-process digest worker delivered two separately addressed messages to SMTP 0.98 s after dispatch. The scheduled occurrence was one second overdue at dispatch. Both messages carried identical twelve PNGs and two Table CSVs, with distinct unsubscribe links. After one unsubscribe, manual delivery sent one message in 0.51 s. |
| SC-005, isolation and withdrawal | Every checked session returned its expected count of ten or three. Contract checks covered guest drill and export, warm revocation, rollback and workspace gate closure. After withdrawal, 300 requests across 74 distinct page, embed and widget-action URLs returned empty 404 responses. |
| SC-006, embedding and external readings | Chromium loaded the dashboard inside the Operating report article of a local TiddlyWiki 5.4.1 installation, through the CE HTTPS Caddy routes and without a user session. The frame showed twelve widgets, seven charts and the owner count of ten. The browser resolved the signed embed's CSV link successfully. An actual Docker HTTP fixture returned 42 at the approved internal destination and was denied when the approval was removed. |

T043 remains open for the shared staging workload and end-user acceptance in Confluence, Notion and Google Sites. The TiddlyWiki check covers cross-origin HTTPS framing, CSP, aggregate rendering and downloads. No vendor tenant or staging deployment was available. Locale additions have `machine_translated` status pending native review.
