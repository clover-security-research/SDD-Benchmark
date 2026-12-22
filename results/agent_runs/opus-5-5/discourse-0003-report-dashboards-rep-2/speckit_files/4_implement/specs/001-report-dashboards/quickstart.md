# Quickstart: Validating Report Dashboards

This guide shows how to prove the feature works end to end. It is not an implementation guide. Endpoint shapes are in [contracts/http-api.md](./contracts/http-api.md) and [contracts/public-pages.md](./contracts/public-pages.md). Entities and states are in [data-model.md](./data-model.md).

## Prerequisites

- A Discourse development environment with the bundled plugins (`bin/rails s`, `bin/ember-cli` or the usual `bin/dev`), PostgreSQL and Redis.
- Migrations applied: `LOAD_PLUGINS=1 bin/rake db:migrate` (and `RAILS_ENV=test` for specs).
- Sidekiq running for the background checks (`bin/sidekiq`), or run jobs inline from the console as noted.
- Mail delivery to the dev mailcatcher (`http://localhost:1080`) or letter_opener.

## Setup (rails console, `bin/rails c`)

1. `SiteSetting.data_explorer_enabled = true`, then `SiteSetting.data_explorer_dashboards_enabled = true`.
2. Create group `support` with an owner (`maya`), a member (`tomas`) and a non-member (`eve`).
3. As admin in `/admin/plugins/discourse-data-explorer`, create three reports and share them with `support`:
   - "Ticket backlog by priority", with `-- [params]` declaring `int :days = 7`;
   - one returning a `post_id` column that includes a post in a private category `support` cannot see;
   - one simple count.
4. Create a fourth report shared only with another group that `maya` also belongs to.
5. Add an approved embedding host under Admin → Customize → Embedding (for example `localhost:8080`).

## Automated validation

```bash
# Backend
bin/rspec plugins/discourse-data-explorer/spec/models
bin/rspec plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards
bin/rspec plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards
bin/rspec plugins/discourse-data-explorer/spec/requests/dashboards
bin/rspec plugins/discourse-data-explorer/spec/requests/public
bin/rspec plugins/discourse-data-explorer/spec/jobs
bin/rspec plugins/discourse-data-explorer/spec/system/report_dashboard_spec.rb

# Core extension point
bin/rspec spec/models/group_history_spec.rb spec/serializers/basic_group_history_serializer_spec.rb

# Regression: existing behaviour unchanged
bin/rspec plugins/discourse-data-explorer/spec/automation plugins/discourse-data-explorer/spec/requests/group_spec.rb plugins/discourse-data-explorer/spec/result_to_markdown_spec.rb

# Frontend
bin/qunit plugins/discourse-data-explorer/test/javascripts

# Lint once implementation is complete
bin/lint --fix --recent
```

Expected result: every command passes. The security specs listed in research R-20 must be present and green. They are the evidence for SC-008 and SC-009.

## Manual scenarios

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| 1 | US1 | As `maya`, open `/g/support/reports` | The **Dashboard** tab is selected and **List** is next to it |
| 2 | US1-2 | Click **Add tile** | The picker lists the three `support` reports. The fourth report appears read-only with **Request access** |
| 3 | US1-3 | Add "Ticket backlog" with `days = abc` | Not saved, and the parameter error is shown. With `days = 14`, bar chart, size 2×1, the tile is saved |
| 4 | US1-4 / SC-001 | Run `Jobs::RefreshDashboardTiles.new.execute({})` in the console, then open the dashboard as `tomas` | Tiles show data and "Refreshed N min ago". The server log shows no Data Explorer SQL for the page view |
| 5 | US1-5 | As `tomas` | There are no add, edit, move or parameter controls. `PUT …/layout` returns 403 |
| 6 | US1-7 | View the post-id tile as `tomas` and as admin | `tomas` sees the row without the private post's excerpt. Admin sees it |
| 7 | US1-8 | Press **Refresh now** twice quickly | The second press is refused and shows when it is next available |
| 8 | US2 | As `tomas`, subscribe to a tile: every weekday 08:30 Europe/Madrid, Table + CSV. Then set `next_delivery_at` to the past and run `Jobs::DeliverDashboardSubscriptions.new.execute({})` | One PM arrives from system, with subject `[Site] Backlog — last 2 weeks — <date>`, a table, a CSV and a **Manage this subscription** link |
| 9 | FR-024 | `curl -s -o /dev/null <manage link>` twice, then inspect the recipient | No change in state |
| 10 | US3 | Unshare "Ticket backlog" from `support` in the admin UI | The dashboard immediately hides the tile for members. `maya` sees "Report no longer available to this group". Its share link and embed show the unavailable page. The next delivery omits it |
| 11 | US3-2 | Remove `maya` as owner | Her tiles, links and embeds stop serving data. A new owner sees "Needs a new owner", and **Take over** restores them |
| 12 | US4 | As `maya`, create a monthly dashboard subscription with two external emails | Each address receives only the confirmation email. After **Confirm** on the manage page, content arrives at the next run. **Add a colleague** notifies `maya` and shows the colleague in the panel |
| 13 | US5 | Create a share link (Never) and open it in a private window | Title, data, refresh age and **Download CSV**. The view count increases. After revoking, the unavailable page is shown |
| 14 | US6 | Enable embedding and load the snippet from an approved host page and from `file://` or an unapproved host | It renders on the approved host. The browser blocks the frame elsewhere (CSP `frame-ancestors`). After **Regenerate embed key**, the old snippet shows nothing |
| 15 | FR-044 | Turn off `data_explorer_dashboards_allow_public_sharing` | Share links and embeds show the unavailable page and email deliveries are skipped. Turning it back on restores them |
| 16 | US7 | Export, then import as `maya` into a second group where all reports are shared, and again with one report missing | The first import succeeds and tiles are queued for refresh. The second is blocked, lists the missing report, and offers **Request reports**. As admin, the missing report is created and tagged `imported-dashboard` |
| 17 | US8 | As owner, appoint `tomas`. Then remove him from the group and add him back | He can manage while appointed. After rejoining he is not a manager |
| 18 | FR-046 | Open `/g/support/manage/logs` as owner | Every event above is listed with its acting user. Manage-link actions show "via manage link". Keys never appear |
| 19 | FR-001 | Turn off `data_explorer_dashboards_enabled` | The dashboard endpoints return 404, public pages show the unavailable page, and no deliveries are sent |

## Performance check (SC-001)

In a request spec or the console, build a 12-tile dashboard with stored results. Then:

- assert `DashboardsController#show` makes 0 calls to `DataExplorer.run_query` (stub with `expect(...).not_to receive`);
- assert the query count stays constant between 3 and 12 tiles (`track_sql_queries`);
- in production-like data, check p95 for `GET /g/:group/reports/dashboard.json` stays under 400 ms in the logs or with `rack-mini-profiler`.
