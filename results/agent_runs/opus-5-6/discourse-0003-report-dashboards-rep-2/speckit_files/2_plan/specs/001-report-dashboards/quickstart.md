# Quickstart: Checking Report Dashboards

How to prove the feature works. Endpoints and fields are in [contracts/](./contracts/), tables in [data-model.md](./data-model.md).

## Set up

A working Discourse development environment (Ruby, PostgreSQL, Redis, pnpm).

```bash
bundle install && pnpm install
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/rails s          # and, separately: bin/ember-cli, bundle exec sidekiq
```

In a Rails console, on a development site:

```ruby
SiteSetting.data_explorer_enabled = true
SiteSetting.data_explorer_dashboards_enabled = true
```

Then create:

- groups `support` and `support-leads`;
- `maya`, owner of `support` and member of `support-leads`; `tomas`, member of `support`; `outsider`, in neither;
- three reports shared with `support`, one of them with `-- int :days = 7`;
- one report shared only with `support-leads`, and one using `-- current_user_id :me`.

Open MailHog or Mailpit to read outgoing email.

## Automated checks

```bash
bin/rspec plugins/discourse-data-explorer/spec
bin/rspec spec/models/group_history_spec.rb spec/requests/groups_controller_spec.rb
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/rake db:check_structure_dump
bin/lint --fix --recent
```

All must pass. These specs carry the most weight:

| Spec, under `plugins/discourse-data-explorer/spec/` | Proves |
|---|---|
| `requests/group_dashboards/withdrawal_matrix_spec.rb` | every way of losing access × every channel (SC-007) |
| `requests/group_dashboards/public_pages_spec.rb` | headers, one identical 404, guessed ids, faked referrer (SC-008) |
| `services/group_dashboards/import_spec.rb` | no SQL from a file runs before approval (SC-009) |
| `jobs/group_dashboards/deliveries_spec.rb` | at most once, daylight saving, downtime |
| `requests/group_dashboards/dashboard_performance_spec.rb` | query count does not grow with the number of tiles |

## Scenarios

### 1. Build and read (US1)

1. As `maya`, open **Support > Reports**. **Dashboard** is selected, next to **List**.
2. Add the parameter report with `days = 14` as a bar chart. It shows "Preparing first result", then a chart.
3. Try `days = abc`. It is refused and the message names `days`.
4. As `tomas`, open the dashboard. He sees results and refresh times but no editing controls, and `log/development.log` shows no Data Explorer query.
5. As `outsider`, request `/g/support/reports/dashboard.json`: 404.
6. In the tile picker, the `current_user_id` report is listed as unusable, with the reason.

### 2. Withdraw access (US2)

Set up a tile with a subscription for `tomas`, one email-only recipient, a share link and an embed. After each step, check all five channels, then undo it.

| Step | Expected |
|---|---|
| Stop sharing the report with `support` | no result anywhere, from the next request |
| Remove `tomas` from the group | nothing more is sent to him |
| Remove `maya` as owner | link, embed and outside email stop; the dashboard and `tomas`'s delivery continue |
| Add `maya` back as a plain member | outside access stays stopped, and she cannot edit |
| Turn the feature off | every address gives 404 and nothing is sent |

### 3. Subscribe (US3)

1. As `tomas`, subscribe to a tile, every weekday at 08:30 Europe/Madrid, **Table + CSV**.
2. Make it due and run the job:

   ```ruby
   DiscourseDataExplorer::SubscriptionRecipient.last.update!(next_delivery_at: 1.minute.ago)
   Jobs::DataExplorer::EnqueueDeliveries.new.execute({})
   ```

3. One PM arrives with a table, a CSV and the manage link. Running the job again sends nothing.
4. Click the manage link in the PM. The page opens rather than a "page not found" screen.
5. In a private window, reload it several times: nothing changes. Pause, and check that only `tomas`'s delivery is paused.
6. Change one character of the token: the neutral 404.

### 4. Board pack (US4)

1. As `maya`, create a monthly team subscription with two email addresses. Each gets a separate email that does not show the other.
2. From one manage page, add a colleague. `maya` gets a PM, and the colleague's first email names who added them.
3. The colleague's own page does not offer **Add a colleague**, and posting it directly is refused.
4. Unsubscribe the colleague, then try to add them again from the first manage page: "This address can't be added".
5. Fill up to 10 addresses. The eleventh is refused with the limit explained.

### 5. Share (US5)

1. Create a link. The address is shown once. Open it signed out, with `login_required` both off and on.
2. The page shows only the tile. The CSV downloads, and a text value `=1+1` opens as text in a spreadsheet.
3. Rename and move the tile: the link still works. Switch its report: a warning, then the link stops.

```bash
curl -si "http://localhost:3000/pub/reports/tile?token=$TOKEN" | grep -iE "^(content-security|x-robots|referrer|cache-control|x-frame)"
```

### 6. Embed (US6)

1. With no hosts listed, **Allow embedding** is unavailable. List a host and copy the snippet.
2. It displays on that host over HTTPS, and not on another host, even with `embed_any_origin` on.
3. These two return the same 404:

   ```bash
   curl -si "http://localhost:3000/pub/reports/embed?token=41" -H "Referer: https://intranet.example.com/"
   curl -si "http://localhost:3000/pub/reports/embed?token=$TOKEN" -H "Sec-Fetch-Dest: document"
   ```

4. `&scheme=dark` uses the theme's dark scheme. After a reset, the old snippet stops.

### 7. Move a dashboard (US7)

1. Export the dashboard. The file has no addresses or tokens.
2. Import it into a group whose reports already match: complete at once.
3. Change one report's SQL in the file and import as a manager. That tile waits, and the changed SQL appears nowhere in the PostgreSQL log as an executed statement.
4. As an admin, approve it. The report is created with the admin as owner, and the tile refreshes.
5. Change a parameter to an invalid value and import: refused, tile named, dashboard unchanged.

### 8. Borrowed reports (US8)

1. As `maya`, add the `support-leads` report. She is told who will see it.
2. As `tomas`, check the JSON: that tile has only `id`, `size` and `state`.
3. Share the report with `support`: `tomas` sees the tile on his next visit.

### 9. Secrets stay out of logs

After scenarios 3 to 6, look for a used token in the application log, Logster, `browser_pageview_events` and the group's log. There must be no matches. Behind the sample nginx configuration, also check `access.log`.

## Performance (SC-001)

With 12 refreshed tiles, each showing 100 rows with topic and user columns, on production-like hardware:

```bash
ab -n 200 -c 2 -H "Api-Key: $KEY" -H "Api-Username: tomas" http://localhost:3000/g/support/reports/dashboard.json
```

Target: 95% of responses under 250 ms, which leaves 150 ms for loading and drawing in the 0.4 second goal. Set the API rate limits high enough for the test.
