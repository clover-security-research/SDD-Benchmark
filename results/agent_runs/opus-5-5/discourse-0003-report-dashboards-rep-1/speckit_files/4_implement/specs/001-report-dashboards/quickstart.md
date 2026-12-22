# Quickstart: Validating Report Dashboards

**Feature**: `001-report-dashboards` | **Plan**: [plan.md](./plan.md)

This guide lists runnable scenarios that show the feature works from end to end. For endpoint shapes, see [contracts/http-api.md](./contracts/http-api.md). For states and rules, see [data-model.md](./data-model.md). It contains no implementation code.

## Prerequisites

- A local Discourse development environment (Postgres, Redis, Sidekiq) from this repository.
- Run `bundle install` and `pnpm install`.
- Run `bin/rake db:migrate` and `RAILS_ENV=test bin/rake db:migrate` so the plugin migrations are applied.
- Enable the site settings below. You can set them in `/admin/site_settings`, or with `bin/rails runner`:
  - `data_explorer_enabled = true`
  - `data_explorer_dashboards_enabled = true`
  - For US6 only: `data_explorer_dashboards_embed_hosts = localhost:3001` (the host serving the test intranet page).
  - For CSV PMs: `authorized_extensions` must include `csv`.
- Seed data, created through the admin Data Explorer UI or in `bin/rails console`:
  - A group `support` with owner `maya`, member `tomas`, and outsider `olivia`, who is not a member.
  - Three queries shared with `support`. One of them, "Ticket backlog by priority", declares `-- int :days = 7`.
  - One query that declares `current_user_id`, also shared with `support`. It must **not** appear in the picker.
  - One query shared only with `support-leads`. It must **not** appear in the picker (D1).

## Automated suites

Run these commands from the repository root:

```bash
bin/rspec plugins/discourse-data-explorer/spec/models/dashboard*
bin/rspec plugins/discourse-data-explorer/spec/services/dashboards
bin/rspec plugins/discourse-data-explorer/spec/jobs/dashboards
bin/rspec plugins/discourse-data-explorer/spec/requests/dashboards
bin/rspec plugins/discourse-data-explorer/spec/requests/dashboards/security_spec.rb
bin/rspec plugins/discourse-data-explorer/spec/system/dashboards
bin/rspec spec/models/group_history_spec.rb            # core extension point (R12)
bin/qunit plugins/discourse-data-explorer/test/javascripts/integration/components/dashboard
bin/qunit plugins/discourse-data-explorer/test/javascripts/acceptance/group-dashboard-test.js
bin/lint --fix <changed files>
```

**Expected result**: everything is green. The security spec is the gate for SC-008 and SC-009.

## Manual validation scenarios

Each scenario below corresponds to one user story, and the bold labels give the expected outcome.

### 1. Build a dashboard (US1, FR-005–FR-016)

1. Sign in as `maya` and open `/g/support/reports`.
   - **Expect**: the **Dashboard** tab is selected and a **List** tab is shown.
2. Click **Add tile**.
   - **Expect**: the picker lists the three `support` reports. It does not list the `current_user_id` report or the `support-leads` report.
3. Add "Ticket backlog by priority" as a bar chart, size 2×1, title "Backlog — last 2 weeks", with `days` set to `abc`.
   - **Expect**: an inline error on `days`, and no tile is created.
4. Change `days` to `14` and save.
   - **Expect**: the tile appears showing "Waiting for first refresh".
5. Run Sidekiq, or `bin/rails runner 'Jobs::DataExplorer::ScheduleDashboardTileRefreshes.new.execute({})'`, then reload.
   - **Expect**: the chart renders with "Refreshed less than a minute ago".
6. Click **Refresh now** twice within one minute.
   - **Expect**: the second click shows the retry message with a wait time (`429`).
7. Drag the tile to a new position, then reload as `tomas`.
   - **Expect**: the new order is shown.
8. With `data_explorer_dashboards_max_tiles = 1`, try to add another tile.
   - **Expect**: a "maximum of 1 tiles" message.

### 2. Member view and access (US2, FR-002, FR-009, FR-012, SC-001)

1. As `tomas`, open the dashboard.
   - **Expect**: all tiles are shown with no editing, sharing, export or import controls.
2. As `olivia`, request `/g/support/reports/dashboard.json`.
   - **Expect**: `404`, the same as `/g/support/reports.json`.
3. Add a "Top posts" tile whose results include a post in a category `tomas` cannot see.
   - **Expect**: `tomas` sees the raw id but no title or excerpt card.
4. Performance check: the request spec asserts a constant SQL query count for 1 and 12 tiles, and that `DataExplorer.run_query` is never called. Optionally, run `ab -n 200 -C "<session cookie>" http://localhost:3000/g/support/reports/dashboard.json`.
   - **Expect**: p95 below 400 ms on a development machine with 12 seeded tiles.

### 3. Self-subscription (US3, FR-017–FR-021)

1. As `tomas`, subscribe to the "Backlog" tile: **Every weekday**, 08:30, Europe/Madrid, **Table + CSV**.
   - **Expect**: the next delivery is shown in Madrid time.
2. In `bin/rails console`, use `freeze_time` or set `next_delivery_at` to the past for that recipient, then run `Jobs::DataExplorer::DeliverDueSubscriptions.new.execute({})` and drain Sidekiq.
   - **Expect**: exactly one PM from `system`, titled `[<site title>] Backlog — last 2 weeks — <date>`, with the table, a CSV upload and a **Manage this subscription** link.
3. Run the job again immediately.
   - **Expect**: no second PM.
4. Remove `tomas` from `support` and make the subscription due again.
   - **Expect**: nothing is delivered.
5. As a member, POST a subscription that includes `emails`.
   - **Expect**: `403`.

### 4. Team subscription and manage page (US4, FR-018–FR-025, D3, D4, D8)

1. As `maya`, create a **Monthly** team subscription to the whole dashboard with `tomas` and two outside addresses. Then try adding an 11th address (with the default limit of 10).
   - **Expect**: the 11th address is rejected.
2. Deliver it as in step 3.2.
   - **Expect**: `tomas` gets a PM. Both outside addresses get an email, visible in `/admin/email/sent` and in MailHog/letter_opener, with an `EmailLog` of type `data_explorer_dashboard_subscription` and a `List-Unsubscribe` header.
3. Deliver twice and compare the manage URLs for one recipient.
   - **Expect**: they are identical. Each URL holds a long opaque token with no numeric ids.
4. `curl -s <manage-url>` twice, which simulates a link scanner.
   - **Expect**: `200`, with the recipient's settings unchanged in the database. The page shows no other addresses.
5. In a browser, open the manage URL, change the delivery time to 07:00 and confirm.
   - **Expect**: only that recipient's `next_delivery_at` changes.
6. Use **Add a colleague** with a new address.
   - **Expect**: the colleague gets a notice email with their own manage link; `maya` sees the address marked as "Added by a colleague" and can remove it; the group logs at `/g/support/manage/logs` show the entry.
7. Fill the subscription to the limit, then try **Add a colleague** again.
   - **Expect**: a limit message.
8. Remove `maya`'s owner status (and any designation), then make the subscription due.
   - **Expect**: email-only recipients receive nothing; `tomas` still gets the PM.
9. A second manager takes the subscription over.
   - **Expect**: email delivery resumes.
10. Simulate a hard bounce for an outside address: process a bounce email through `Email::Receiver` with that email's `bounce_key`, enough times to reach `bounce_score_threshold`.
    - **Expect**: the recipient is paused with reason `bounced`, and managers can see this.

### 5. Share links (US5, FR-027–FR-030)

1. As `maya`, open **Sharing** on a tile and create a link with expiry **Never**. Open it in a private window.
   - **Expect**: the title, stored result, refresh age and **Download CSV** are shown, and the view count goes up by 1.
2. Rename and resize the tile, then reload the link.
   - **Expect**: it shows the same tile with the new title.
3. Each of the following, in turn, should make the link show the generic "This link is no longer available" page (`404`) with no tile data: revoke it, unshare the report from `support` in admin, remove `maya` as manager, or change one character of the token.
4. Request 30 bad tokens from one IP within a minute.
   - **Expect**: `429` after the limit, with the same page.

### 6. Intranet embed (US6, FR-031–FR-035)

1. With `data_explorer_dashboards_embed_hosts` empty, open **Sharing**.
   - **Expect**: **Allow embedding** is disabled, with the admin message.
2. Set the host to `localhost:3001`, turn embedding on and copy the snippet into a static HTML page. Serve it with `python3 -m http.server 3001` from a scratch directory and open `http://localhost:3001/`.
   - **Expect**: the tile renders. The response headers include `frame-ancestors http://localhost:3001 https://localhost:3001`.
3. Serve the same page on port 3002, which is not allowed.
   - **Expect**: the browser refuses to frame the tile.
4. `curl -s http://localhost:3000/reports/embed/tiles/<key>` with no Referer, or with a Referer from a disallowed host.
   - **Expect**: `404` and no data.
5. Add `?scheme=dark`.
   - **Expect**: dark styling.
6. Click **Regenerate**.
   - **Expect**: the old snippet stops rendering.

### 7. Export and import (US7, FR-036–FR-041, D6)

1. As `maya`, click **Export dashboard**.
   - **Expect**: `support.dcdashboard.json` is downloaded and matches [contracts/dcdashboard-file.md](./contracts/dcdashboard-file.md).
2. Edit the file to add one tile whose report does not exist. Then, as `maya`, click **Import dashboard** and choose the file.
   - **Expect**: the confirmation lists every tile, marking each as "Will attach" or "Awaiting admin approval", and warns that the current tiles will be replaced.
3. Confirm.
   - **Expect**: the attached tiles render after the refresh. The new tile shows **Pending admin approval** with no data. `DiscourseDataExplorer::Query.count` is unchanged.
4. As an admin, open `/review`.
   - **Expect**: the imported report item shows the SQL. **Approve** creates the query tagged `imported-dashboard` and shared with `support`, and the tile becomes active.
5. Import a file in which one tile has `"size": "3x3"`.
   - **Expect**: `422` names that tile, and the existing tiles are unchanged.

### 8. Report managers (US8, FR-003, FR-004)

1. As the owner `maya`, open the Reports **Managers** panel and designate `tomas`.
   - **Expect**: `tomas` sees the manager controls, and the group logs show "Report manager added".
2. As `tomas`, try to designate someone else.
   - **Expect**: `403`, and the control is hidden.
3. Remove `tomas` from the group.
   - **Expect**: `tomas` no longer appears in the manager list, and tiles he last saved show "Needs a report manager to re-save" to managers.

### 9. Feature switch (FR-001)

Set `data_explorer_dashboards_enabled = false`.

- **Expect**: the Reports page shows only the list. Every dashboard, share, embed and manage URL returns `404`. The scheduler jobs do nothing.

Re-enable the setting.

- **Expect**: the data is intact.
