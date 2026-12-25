# Quickstart: Validating Report Dashboards

How to prove the feature works end to end. Expected payloads and pages are in [contracts/](./contracts/); states and rules are in [data-model.md](./data-model.md).

## Prerequisites

A working Discourse development environment (PostgreSQL, Redis, Ruby, Node, pnpm) with bundled plugins.

```bash
bundle install && pnpm install
LOAD_PLUGINS=1 bin/rake db:migrate
LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:migrate
bin/dev
```

In the Rails console:

```ruby
SiteSetting.data_explorer_enabled = true
SiteSetting.data_explorer_report_dashboards_enabled = true
```

Create a group `support` with an owner (Maya), two members (Tomás, Priya), and share three reports with it. One should have a required `days` integer parameter, one should return `topic_id` with some topics in a category only Maya can read, and one should return a single number. Emails appear in MailHog or Mailpit at `localhost:8025`.

## Automated checks

```bash
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/integration/report_dashboards_access_spec.rb
bin/rspec spec/lib/email/sender_spec.rb
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/lint --fix --recent
```

`report_dashboards_access_spec.rb` is the release gate for User Story 2: it removes access in each possible way and checks every surface. All existing Data Explorer specs must pass unmodified (FR-055).

## Scenarios

### 1. Dashboard (US1)

1. As Maya, open `/g/support/reports`. **Dashboard** is selected and **List** works.
2. Add a bar tile with `days` empty, then `abc`. Each is refused and names `days`. Save with `14`.
3. As Tomás, open the dashboard. Results and "Refreshed N min ago" show, with no editing controls. The Rails log shows no Data Explorer query. The topic tile has cards only for topics he can read.
4. As a user outside the group, request `/g/support/reports/dashboard.json`: `404`, same as `/g/support/reports.json`.
5. As Maya, reorder with the keyboard in **Arrange**. Save an edit from two browser windows: the second is asked to reload.

### 2. Access removal (US2)

Give one tile a subscription with an email recipient, a share link and an embed. Remove the report from the group as an admin. Without waiting for a refresh, check the dashboard, share page, CSV, embed and next delivery: none has the result. Share the report again: all work. Then remove Priya as manager: only her links and email deliveries stop.

### 3. Subscriptions (US3)

Create a personal and a team subscription, then bring them forward:

```ruby
DiscourseDataExplorer::ReportDashboards::Recipient.update_all(next_delivery_at: 1.minute.ago)
Jobs::EnqueueReportDeliveries.new.execute({})
```

Expect one PM per member and one email per address, with the CSV attached to the email itself. Run the job again: nothing more is sent. The email is listed in **Admin > Emails > Sent**.

### 4. Manage link (US4)

Compare links from two emails: identical. Open one in a private window and reload it several times: nothing changes. Pause, resume, change the time, and add a colleague. The colleague gets an invitation and no report until they confirm. Change one character of the link: the "not available" page.

### 5. Share link (US5)

Create a link and open it signed out, with `login_required` off and then on. Check the headers with `curl -I`. Move and rename the tile: the link still works. Revoke it: the page is the same as for a made-up token.

```bash
diff <(curl -s "$BASE/report-shares/$REVOKED") <(curl -s "$BASE/report-shares/$(openssl rand -hex 32)")
```

### 6. Embed (US6)

Serve two HTML pages containing the snippet from different hosts, and list one under **Admin > Customize > Embedding**. Only that one shows the tile, also when `embed_any_origin` is on. Core lists hosts as `https://`, so use HTTPS locally. Remove the host, turn embedding off, and replace the identifier: each stops the tile on the next load.

### 7. Export and import (US7)

1. Export as a manager: no SQL unless the report is marked exportable.
2. Import on a second site as a manager. Matched tiles work; others show "Waiting for admin approval". No report was created or shared.
3. Break one tile's parameter in the file: the import is refused, names that tile, and leaves the dashboard as it was.
4. As an admin, review the SQL and approve. The tile starts working without the manager; the report is tagged `imported-dashboard`.

### 8. Feature off

Turn the setting off: the Dashboard tab goes, public links return `404`, and jobs send nothing. Turn it on: tiles and links are back and no backlog is sent.

## Performance check

Seed a dashboard with 12 tiles of 1000 rows including topic, user and post columns, request it 100 times as a member, and check that 95% finish in under 400 ms (SC-001). A request spec also checks that the query count does not grow with the number of tiles.
