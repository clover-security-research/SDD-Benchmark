# Quickstart: validating Report Dashboards

Validation guide only. Behaviour is defined in [spec.md](./spec.md); data in [data-model.md](./data-model.md); endpoints in [contracts/](./contracts/).

## Prerequisites

- Dev environment per the repo README (Ruby, Node with `pnpm`, PostgreSQL, Redis); `bin/rails db:migrate` run with `LOAD_PLUGINS=1`.
- Site settings: `data_explorer_enabled` on; `data_explorer_dashboards_enabled` on (off by default).
- Seed data: an admin; a group `team` with an owner, a marked manager, two plain members; two reports shared with `team` (one with a date parameter); a third report shared with another group only; at least one embedding host under Admin > Customize > Embedding for the embed scenarios.

## Automated checks

```bash
bin/rspec plugins/discourse-data-explorer/spec          # model, service, job, lib, request specs
bin/rspec plugins/discourse-data-explorer/spec/system   # needs a browser; dashboard, sharing, manage-page flows
bin/qunit plugins/discourse-data-explorer/test          # tile rendering, visualization fallback, forms
bin/lint --fix <changed files>
pnpm lint:types                                          # model-types.ts Fields interfaces and type tests
```

Specs that must exist and pass map to the success criteria:

| Check | Covers |
|---|---|
| Opening the dashboard issues no report execution (spy on `DataExplorer.run_query`) and a fixed query count with 12 tiles | FR-010, SC-001 |
| Four-channel revocation matrix: for each trigger (unshare report, member leaves, manager demoted, report hidden, creator suspended, setting off) assert dashboard, delivery, share link and embed all deny | US2, FR-012, FR-055, SC-003 |
| Non-admin attempts to create/alter a report through tile, subscription, import (including crafted files) all fail | FR-016, FR-042, SC-005 |
| Manage token identical across deliveries, survives path-preserving rewriting, GET never mutates, 1,000 neighbouring ids return neutral 404 | FR-028 to FR-031, SC-004 |
| Schedule edge cases: DST forward/back, 31st in short months, weekday-only, downtime missed once | FR-022, SC-006 |
| Concurrency: simultaneous layout saves keep all tiles; concurrent adds respect tile and recipient limits; double-claim of a due recipient delivers once | FR-013, FR-018, D-07 |
| Import file hardening: oversize, bad version, over tile limit, bad parameter, malformed JSON, nested depth | FR-044, FR-045 |

## Manual scenarios

1. **Build a dashboard (US1, SC-002).** As the manager open `/g/team/reports`; confirm the **Dashboard** tab is default and **List** remains. Add three tiles (bar chart with `days = 14`, number, table). Try a non-date value for a date parameter: expect a message naming the parameter. Reorder; reload; order persists. Press **Refresh now** twice: the second is declined. As a plain member open the page: no edit controls; `rows` are stored data and the server log shows no report run.
2. **Revocation (US2).** Create a share link, enable embedding, add a subscription for a member. In Admin, unshare the report from `team`. Without waiting for a refresh: dashboard shows no data for the tile, the share URL and embed URL return the neutral "unavailable" page, and a forced delivery run (`Jobs::EnqueueDashboardDeliveries.new.execute({})`) sends nothing. Share the report again; after the next refresh everything works again.
3. **Subscribe by PM (US3).** As a member subscribe to a tile, every weekday 08:30 Europe/Madrid, Table + CSV. Travel time in a Rails console (`freeze_time`) to the due time, run the delivery job: a system PM arrives with a 100-row table, "Refreshed N min ago", the CSV, and a manage link. Nothing on Saturday.
4. **Team subscription and manage page (US4).** As the manager add a group member and five emails; run the delivery job; check emails in `/logs/` (dev mail catcher). Open a manage link in a private window: page loads and nothing changes until you press an action; pause yourself, add a colleague (counts toward 10, appears in the manager's list and the group's activity log).
5. **Share link (US5).** Create a 90-day link; open it signed out; download the CSV; rename/resize the tile and confirm the link still works; check response headers for `X-Robots-Tag` and `Referrer-Policy`; revoke and reload: neutral page.
6. **Embed (US6).** Enable embedding (confirm the exposure notice). Serve a local HTML page from an allowed host containing the snippet: the tile renders. From an unlisted host, or with `Referer` stripped (`curl` without header): neutral 404. Turn it off: embed stops. Remove all embedding hosts: the toggle is disabled with a reason.
7. **Export/import (US7).** Export as manager (no SQL in the file) and as admin (SQL included). Import the manager file into another group's dashboard: preview lists removals, confirm replaces tiles. Rename a report on the target site and import as manager: fails listing the report; import as admin: report is created, tagged `imported-dashboard`, shared with the group.
8. **Feature off.** Turn `data_explorer_dashboards_enabled` off: the group Reports page matches today's behaviour, share/embed/manage URLs are neutral 404, no refreshes or deliveries run; turn it on: data is back.

## Performance spot-check

With 12 tiles of 1,000 rows each, time `GET /g/team/reports/dashboard` 100 times (`bin/rails runner` benchmark or `ab`): p95 under 400 ms. Seed 600 stale tiles and run the refresh scheduler: only 200 enqueued per run, oldest first.
