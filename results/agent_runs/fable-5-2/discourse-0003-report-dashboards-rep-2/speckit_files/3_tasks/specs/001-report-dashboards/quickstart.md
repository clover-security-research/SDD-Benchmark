# Quickstart: validating Report Dashboards

**Feature**: `001-report-dashboards` | Related: [plan.md](./plan.md), [data-model.md](./data-model.md), [contracts/](./contracts/)

A run guide for proving the feature works end to end. It contains no implementation code.

## Prerequisites

- A working Discourse development environment for this repository (`bundle install`, `pnpm install`, database migrated).
- The bundled Data Explorer plugin (`plugins/discourse-data-explorer`).
- Mail capture in development (MailHog or the `/letter_opener`-style tool your environment uses) to read outgoing email.

## Setup

```bash
bin/rails db:migrate                       # creates the data_explorer_dashboard_* tables
bin/rails c
```

In the console (or in Admin > Settings):

```ruby
SiteSetting.data_explorer_enabled = true
SiteSetting.data_explorer_dashboards_enabled = true
```

Then, as an admin in the browser:

1. Create a group `support` with one owner (Maya), one ordinary member (Tomás) and one non-member user (Nina).
2. In Admin > Plugins > Data Explorer create two reports — one with a declared `int :days` parameter, one returning a `user_id` and a `topic_id` column — and share both with `support`.
3. Create a third report shared with a different group that Maya also belongs to.
4. Create a fourth report that declares a `current_user_id` parameter and share it with `support`.
5. Add `intranet.example.test` under Admin > Customize > Embedding.

To avoid waiting for schedules, trigger jobs from the console:

```ruby
Jobs::ScheduleDashboardTileRefreshes.new.execute({})
Jobs::ReconcileReportDashboards.new.execute({})
Jobs::DeliverDueDashboardSubscriptions.new.execute({})
```

## Automated checks

```bash
# Backend (models, services, jobs, request specs, security specs)
bin/rspec plugins/discourse-data-explorer/spec

# Focused runs while developing
bin/rspec plugins/discourse-data-explorer/spec/requests/dashboards
bin/rspec plugins/discourse-data-explorer/spec/requests/public
bin/rspec plugins/discourse-data-explorer/spec/system/report_dashboard_spec.rb

# Frontend
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/qunit --filter "report dashboard"

# Before handing off
bin/lint --fix --recent
```

Expected: all green; the existing Data Explorer specs pass unchanged (FR-049).

## Manual scenarios

Each scenario lists the story it proves and the outcome to expect. Endpoint shapes are in [contracts/member-api.md](./contracts/member-api.md) and [contracts/public-endpoints.md](./contracts/public-endpoints.md).

### 1. Feature flag (US1 scenarios 1–2, FR-001)

- With the setting **off**: `/g/support/reports` looks exactly as before; `GET /g/support/reports/dashboard.json` and any `/data-explorer/share/...`, `/embed/...`, `/subscriptions/manage/...` address return 404.
- With the setting **on**: Group > Reports shows Dashboard (selected) and List tabs.

### 2. Build a dashboard (US1 scenarios 3–8, 10)

- As Maya: add a bar-chart tile from the parameterised report with `days = 14`, a number tile and a table tile; reorder them.
- Enter `days = abc` → save is refused and the message names `days`.
- The picker lists the fourth report as unavailable with the reason; it lists the third report under "Your other reports".
- Run the refresh scheduler from the console → tiles show data and "Refreshed N min ago".
- As Tomás: all group tiles are visible with no edit controls; the tile built from Maya's other report is absent; the user and topic cells render as cards.
- As Nina: the dashboard address is not found.
- Check `QueryStat` / `last_run_at` for the reports before and after Tomás loads the dashboard: unchanged (no report ran).
- Click Refresh now twice within a minute → the second is refused.

### 3. Designate a manager (US1 scenario 9, FR-003)

- As Maya, mark Tomás as report manager → Tomás gains the edit controls on this group only. Remove the mark → controls disappear on reload and a manager endpoint called directly returns 403.

### 4. Withdraw access (US2, FR-017–FR-020, SC-003, SC-004)

With a tile that has a subscription, a share link and an embed:

- As admin, stop sharing its report with `support`. Immediately: Tomás no longer sees the tile; Maya sees the placeholder; the share link and embed show the generic page.
- Run the reconciler → the row in `data_explorer_dashboard_tile_results` for that tile is gone.
- Run delivery → the tile is omitted; a tile-only subscription sends nothing.
- Re-share the report, run the refresh scheduler → tile, link and embed work again.
- Remove Tomás from the group → he gets no further deliveries and the dashboard is not found for him.
- Designate a second member, have them create a share link, turn on an embed and add an email-only recipient, then remove their designation → link and embed show the generic page at once; after the reconciler runs the link is revoked, embedding is off, the recipient is paused, and Maya has a personal message listing what stopped.

### 5. Member subscription (US3)

- As Tomás, subscribe to a tile: weekdays 08:30 Europe/Madrid, Table + CSV.
- Set the recipient's `next_delivery_at` to the past in the console and run delivery → one personal message from the system user with the table (≤ 100 rows), the age line, a CSV and a Manage this subscription link.
- A chart tile arrives as a table. With Skip when empty and an empty result nothing is sent.

### 6. Manager subscription with outside recipients (US4)

- As Maya, create a monthly dashboard subscription with Tomás and `board@example.test`.
- Try to add Nina's username → refused. Try to add Nina's email address → refused with the generic message.
- Run delivery → Tomás gets a personal message; the outside address gets an email with the subject format from the spec, an attached CSV, and appears in Admin > Emails > Sent.
- Open the manage link in a signed-out browser: schedule shown, no data, no other recipients. Reload twice → nothing changed. Pause, change time, resume → only that recipient's row changes.
- Compare the manage link in two deliveries → identical.
- Change one character of the token → generic page. Try another recipient's numeric id anywhere in the address → generic page.
- Add a colleague → confirmation email arrives with no data; no delivery reaches the address until Confirm is pressed; Maya is notified and can remove it; the colleague's own manage page has no Add a colleague form.

### 7. Share link (US5)

- As Maya, create a link (default 90 days) → address shown once.
- Signed out: page shows title, result, age, Download CSV; view count goes up by one.
- Rename, resize and move the tile → the same link still shows it.
- Revoke → generic page. Sharing panel for the tile built from another group's report → share and embed unavailable with an explanation.
- Put `=1+1` and `<b>x</b>` in a result cell via a report → shown as text on the page; the CSV cell starts with `'`.

### 8. Embed (US6)

- Turn on Allow embedding → snippet and notice shown.
- Inspect the response: `curl -sI -H 'Sec-Fetch-Dest: iframe' -H 'Referer: https://intranet.example.test/home' <embed URL>` → 200 and `Content-Security-Policy` contains `frame-ancestors https://intranet.example.test` and nothing wider.
- Same request with `Referer: https://evil.example.test/` → generic 404. Request with `Sec-Fetch-Dest: document` → generic 404.
- `?scheme=dark` renders the dark scheme.
- Turn embedding off and on → the old address is dead, the panel shows a new one.
- Guess the next address by editing the token → generic page.

### 9. Export / import (US7)

- As Maya, export → `support.dcdashboard.json`; it contains layout, tile settings and report definitions, and no ids or tokens.
- On a second site (or after editing one report's SQL in the file), import as a non-admin manager: preview lists which tiles attach and which wait; confirm → attached tiles refresh; the other shows "Awaiting admin approval"; `DiscourseDataExplorer::Query.count` is unchanged and nothing from the file has run.
- As admin, open the import requests list, read the SQL, approve → a report tagged `imported-dashboard` exists, shared with the group, and the tile starts refreshing. Reject another → the requester is told.
- Import a file with one bad parameter value, version `2`, or more tiles than the limit → refused, dashboard unchanged, failing tile named.
- Import as admin → missing reports are created immediately.

### 10. Activity log (FR-048)

- Group > Manage > Logs shows entries for the actions above with the acting person, and contains no link addresses.

## Checks to confirm open implementation points

| Point (research) | How to confirm |
|------------------|----------------|
| Per-response `frame-ancestors` survives the CSP middleware (R13) | Request spec asserting the exact header on the embed response with `content_security_policy_frame_ancestors` both on and off |
| Grid reordering with `d-reorderable-list` (R20) | System spec: reorder by drag and by keyboard, reload, order persists |
| Bounce pause for addresses without an account (R14, R15) | Job/request spec simulating repeated bounces for one recipient |
| Dashboard load time (SC-001) | Seed 12 tiles with 200-row results; measure `GET .../dashboard.json` p95 < 400 ms and zero report executions |
