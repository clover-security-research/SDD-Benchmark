# Quickstart: validating Report Dashboards

A run guide for proving the feature works end to end once it is implemented. Interfaces are described in [contracts/](./contracts/), entities in [data-model.md](./data-model.md); this file does not repeat them.

Commands are run from the repository root. `DE` = `plugins/discourse-data-explorer`.

## Prerequisites

- A working Discourse development environment (PostgreSQL, Redis, `bundle install`, `pnpm install`).
- Plugin migrations applied: `bin/rails db:migrate` (and `RAILS_ENV=test bin/rails db:migrate` for specs).
- Sidekiq running in development so background refreshes and deliveries happen (the dev server starts it; otherwise `bundle exec sidekiq`).
- Outgoing mail visible locally (the development environment's mail catcher, or the admin email log).

## One-time setup in development

In `bin/rails c`:

```ruby
SiteSetting.data_explorer_enabled = true
SiteSetting.data_explorer_dashboards_enabled = true

admin   = User.find_by(admin: true)
group   = Group.find_or_create_by!(name: "support")
maya    = Fabricate(:user, username: "maya")   # or use existing users
tomas   = Fabricate(:user, username: "tomas")
group.add(maya); group.add_owner(maya)
group.add(tomas)

query = DiscourseDataExplorer::Query.create!(
  name: "Unanswered topics", user: admin,
  sql: "-- [params]\n-- int :days = 14\nSELECT id AS topic_id, created_at FROM topics WHERE posts_count = 1 AND created_at > now() - (:days || ' days')::interval",
)
DiscourseDataExplorer::QueryGroup.create!(query:, group:)
```

Add two more reports the same way (one returning a single number, one with a label column and a numeric column) to exercise the Number and Bar chart tiles.

## Automated checks

| What | Command | Expected |
|---|---|---|
| All plugin Ruby specs | `bin/rspec DE/spec` | Green, including the pre-existing specs (List tab, running reports and automations unchanged). |
| Dashboard request specs and access matrix | `bin/rspec DE/spec/requests/dashboards` | Green. |
| Services | `bin/rspec DE/spec/services/dashboards` | Green. |
| Jobs (refresh capacity, schedules, reconciliation) | `bin/rspec DE/spec/jobs` | Green. |
| System journeys | `bin/rspec DE/spec/system/dashboards` | Green. |
| Frontend tests | `bin/qunit DE/test/javascripts` | Green. |
| Lint | `bin/lint --fix <changed files>` | No remaining offences. |

## Manual scenarios

Each scenario lists the spec items it demonstrates.

### 1. A dashboard that is ready when you open it (US1; FR-002, FR-007 – FR-019; SC-002, SC-004)

1. Sign in as `maya`, open `/g/support/reports`. **Expect** a Dashboard tab (selected) and a List tab; the List tab shows today's list and running a report from it works as before.
2. Add three tiles (table, number, bar chart) from "Reports shared with this group". Leave a required parameter empty once. **Expect** the save to be refused naming the parameter.
3. **Expect** each tile to show "Waiting for first refresh", then a result within about a minute.
4. Drag a tile to another place; reload. **Expect** the order to persist.
5. Press "Refresh now" twice. **Expect** the second press to say to wait.
6. Sign in as `tomas`, open the dashboard. **Expect** the same tiles with "Refreshed N min ago", no parameter inputs, no manage controls.
7. In `log/development.log`, confirm the request for `/g/support/reports/dashboard.json` contains no `DiscourseDataExplorer Query` statement.
8. Sign in as a user outside the group and request `/g/support/reports/dashboard.json`. **Expect** 404, identical to `/g/support/reports.json`.

### 2. Taking access away (US2; FR-036 – FR-038; SC-005, SC-006)

Starting from scenario 1 with one share link, one embed and one subscription on the same tile (scenarios 3–6 create them):

1. As admin, remove the `support` group from the report. **Expect**, without waiting for any job: the tile is gone from the dashboard for `tomas`; the share link and the embed show the generic "no longer available" page; the next delivery omits the tile.
2. Share the report with the group again. **Expect** the tile back after its next refresh; the share link and embed still unavailable and shown as suspended on the Sharing panel until `maya` re-enables them.
3. Remove `tomas` from the group. **Expect** the dashboard to return 404 for him, his manage link to show the generic page, and no further delivery.
4. Remove `maya`'s ownership. **Expect** her links, embeds and outside recipients to be suspended at once (the share link shows the generic page), a message to the remaining report managers within a minute, and "Confirm" available to another manager.
5. Turn `data_explorer_dashboards_enabled` off. **Expect** the dashboard, share link, embed and manage link all to show nothing; turn it on again and they return.

### 3. Subscribing yourself (US3; FR-020, FR-023 – FR-029)

1. As `tomas`, subscribe to a tile: daily, a time two minutes ahead, his timezone, Table + CSV.
2. **Expect** a personal message from the system user titled `[site] <tile title> — <date>` with the table, the refresh age, a CSV link, the reason sentence and "Manage this subscription".
3. Open the CSV link signed in as `tomas` (downloads) and as another user (404).
4. Trigger a second delivery (set the time ahead again). **Expect** the manage link to be identical.
5. Subscribe to the whole dashboard. **Expect** one message with every tile he can see, in dashboard order.

### 4. Sending to the team and to outside addresses (US4; FR-021, FR-022, FR-030, FR-031; SC-007, SC-010)

1. As `maya`, create a monthly dashboard subscription with `tomas` and one outside address. **Expect** a personal message for `tomas` and an email (visible in the email log) for the address, with the same content.
2. As `tomas`, call the "add recipients" endpoint for someone else. **Expect** 403.
3. Open the outside recipient's manage link in a signed-out browser. **Expect** name, schedule and own settings only; no data, no other recipients. Reload several times. **Expect** nothing to change.
4. Pause, then resume, from the page.
5. Use "Add a colleague". **Expect** a confirmation email; the colleague receives nothing until confirming; after confirming, `maya` sees the colleague marked "colleague" and has been notified; the colleague's manage page has no "Add a colleague".
6. Change one character of a manage token, and try `/data-explorer/subscriptions/manage/1`. **Expect** the generic page both times.

### 5. A share link (US5; FR-040 – FR-043)

1. As `maya`, open a tile's Sharing panel and create a link with the default expiry. **Expect** an unguessable address and a row showing creator, creation date, expiry and view count 0.
2. Open it signed out. **Expect** title, result, age and Download CSV, with a `noindex` header; the view count becomes 1.
3. Rename and move the tile. **Expect** the link to keep working.
4. Edit the tile's parameters. **Expect** a confirmation stating how many links, embeds and recipients are affected.
5. Revoke the link. **Expect** the generic page.
6. Add a tile from "Your other reports" (a report not shared with `support`). **Expect** its Sharing panel to say outside sharing is unavailable and why.

### 6. An intranet embed (US6; FR-044 – FR-049)

1. With no embedding host configured, open the Sharing panel. **Expect** embedding to be unavailable with an explanation.
2. As admin, add `localhost:8000` (or another test host) to the embedding hosts. As `maya`, turn on "Allow embedding", accept the notice and copy the snippet.
3. Serve a page containing the snippet from the listed host (`python3 -m http.server 8000` in a scratch directory). **Expect** the tile to display without a sign-in prompt.
4. Serve the same page from an unlisted host or port. **Expect** the browser to refuse to display the frame.
5. Append `?scheme=dark`, then `?scheme=other`. **Expect** dark, then the default scheme.
6. Regenerate the address. **Expect** the old snippet to show the generic page immediately.

### 7. Export and import (US7; FR-050 – FR-054; SC-009, SC-014)

1. As `maya`, export. **Expect** `support.dcdashboard.json`, valid against [contracts/dashboard-export.schema.json](./contracts/dashboard-export.schema.json), with no results, recipients, links or ids.
2. Import the same file into the same dashboard. **Expect** a confirmation listing each tile as "report found" and what will end; after confirming, the tiles are rebuilt and refresh, with no admin involved.
3. Edit the file: change one report's SQL. Import as `maya`. **Expect** that tile to show "Waiting for admin approval", no new row in `data_explorer_queries`, a message to admins, and the definition on the admin Dashboards tab. Approve it. **Expect** the tile to go live. Repeat and reject. **Expect** the tile to be removed.
4. Import the edited file as an admin. **Expect** the confirmation to list the report to be created with its SQL, and afterwards a report tagged `imported`, shared with the group.
5. Break the file (unknown `version`, a 25th tile, an unknown visualization, a missing required parameter). **Expect** each import to change nothing and to name the failing tile or part.

### 8. Records (FR-055, FR-056)

Open `/g/support/manage/logs` as `maya`. **Expect** an entry, with the acting person, for each management action performed above. Check the admin email log for the outside deliveries.

## Timing check (SC-001)

With 12 tiles on one dashboard and results present, request `/g/support/reports/dashboard.json` repeatedly as a member (for example 200 times with `ab` or `hey` using a session cookie) against a production-mode instance. **Expect** the 95th percentile under 400 ms.
