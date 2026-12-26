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
