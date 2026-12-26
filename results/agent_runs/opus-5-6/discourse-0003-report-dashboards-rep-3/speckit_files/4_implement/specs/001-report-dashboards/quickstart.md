# Quickstart: Validating Report Dashboards

Run from the repository root. Details: [data model](data-model.md), [signed-in API](contracts/group-dashboard-api.md), [public pages](contracts/public-pages.md), [messages](contracts/deliveries-and-events.md).

## Setup

```bash
bundle install && pnpm install
LOAD_PLUGINS=1 bin/rails db:migrate
LOAD_PLUGINS=1 RAILS_ENV=test bin/rails db:migrate
bin/dev                   # see docs/developer-guides/docs/02-development-environments
```

In the admin area, turn on `data_explorer_enabled` and `data_explorer_dashboards_enabled`. Then create:

- group `support` with owner `maya`, member `tomas`; group `support-leads` with `maya` only
- three queries shared with `support`: one with `-- int :days = 14`, one returning a `topic_id` in a category `tomas` cannot see, one with a cell containing `=1+1`, `<img src=x onerror=alert(1)>` and `[x](javascript:alert(1))`
- one query shared only with `support-leads`

Development email can be read with `mailhog`.

## Automated checks

```bash
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec
bin/rspec spec/lib/group_owner_manager_spec.rb spec/lib/email/sender_spec.rb spec/lib/plugin/instance_spec.rb
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/lint --recent
```

The withdrawal matrix (SC-007) and viewer matrix (SC-008) described in [plan.md](plan.md#testing-strategy) must pass before any channel is enabled for a beta site.

## Scenarios

| # | Do | Expect |
|---|---|---|
| 1 | As `maya`, add the three reports as tiles, then open the dashboard as `tomas` | Results with age, no manager controls. `last_run_at` and `QueryStat` unchanged by the visit |
| 2 | As `tomas`, look at the tile with the restricted topic, and at the response body | Bare topic id; the title appears nowhere |
| 3 | As `maya`, add the `support-leads` report; view as `tomas`; ask an admin to share it; approve | Placeholder with four keys in the JSON; after approval, the result |
| 4 | Press Refresh now twice, the second time as another manager | Second gives 429 with the wait |
| 5 | Edit the layout in two browsers | Second save gives 409 and asks to reload |
| 6 | Subscribe `tomas` for a time two minutes ahead | One personal message. In Data Explorer, `SELECT raw FROM posts ORDER BY id DESC LIMIT 1` contains no `token=` |
| 7 | Make a team subscription with two outside addresses | Two separate emails with different manage links. A second delivery repeats the same links |
| 8 | Signed out, `GET` the manage link several times, then change the time | Only the `POST` changes anything |
| 9 | Add a colleague; confirm; have the colleague look for "Add a colleague" | Nothing sent before confirmation; the option is absent for them; managers notified |
| 10 | Create a share link, open signed out with `login_required` on, download the CSV | Works. The `=1+1` cell is prefixed with `'` |
| 11 | Compare a revoked, an expired and an invented link with `curl -i` | Identical status and body |
| 12 | Put the snippet on a listed and on an unlisted host, then turn on `embed_any_origin` | Shows only on the listed host in both cases |
| 13 | `curl` the embed with a made-up code and `Referer: https://listed.example/` | Neutral page, no data |
| 14 | With links, embed and subscriptions active, remove the report from `support`, then share it again | All stop at once, and stay stopped |
| 15 | Remove `maya` as owner, then make her owner again | Her links and embed stay stopped; outside recipients stay paused until a manager confirms |
| 16 | Export as an admin, delete one report, import as `maya` | One tile works, the other waits; its SQL has not run; approval fills it in |
| 17 | Turn the feature off and on | Everything gives 404 while off; only permitted items return |

## Credentials in logs

```bash
grep -rE 'token=[0-9a-f]{64}' log/ && echo LEAK || echo clean
nginx -t -c <container config that includes config/nginx.sample.conf>
```

In Data Explorer, run `SELECT url FROM browser_pageview_events WHERE url LIKE '%report-dashboards%'`. It must return no rows.

## Performance (SC-001)

With 12 tiles of 1,000 rows each, load the dashboard endpoint 100 times as a member. The 95th percentile must be under 400 ms, and the number of SQL statements must not grow with the number of tiles.
