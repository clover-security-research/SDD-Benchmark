# Quickstart: validating Report Dashboards

**Feature**: [spec.md](./spec.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

How to prove the feature works end to end on a development site. Run commands from the repository root.

## Prerequisites

- A working Discourse development environment (database migrated, `bin/rails server` and the frontend dev server running, Sidekiq running or jobs executed inline).
- Mail capture for development (the standard local mail catcher) to read outgoing email.
- Test data:
  - an admin;
  - a group `support` with an owner (`maya`) and a plain member (`tomas`);
  - a second group `leads` that `maya` also belongs to;
  - three reports written by the admin and shared with `support`, one of them with a required parameter (for example an `int :days`), and one more report shared only with `leads`.

## Setup

```bash
bin/rails db:migrate
```

In Admin > Settings: turn on `data_explorer_enabled`, then `data_explorer_dashboards_enabled`. Leave `data_explorer_dashboard_max_tiles` (24) and `data_explorer_subscription_max_external_recipients` (10) at their defaults.

## Automated checks

```bash
bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/lint --fix --recent
```

Expected: all green. The request specs under `plugins/discourse-data-explorer/spec/requests/dashboards/` include three matrices worth reading first:

- **feature off** — every new route answers 404 and no job does anything;
- **no execution on read** — report execution is stubbed to raise while every GET endpoint and public page is requested;
- **revocation** — one tile with a share link, an embed, a self-subscription and a team subscription; access is removed in each possible way and all surfaces are asserted empty, then restored.

## Manual scenarios

Each scenario lists what to do and what must be observed. To avoid waiting for the scheduler, trigger jobs from a Rails console, for example `Jobs::DataExplorerRefreshTiles.new.execute({})` and `Jobs::DataExplorerDeliverSubscriptions.new.execute({})`.

### 1. Build and view a dashboard (US1)

1. As `maya`, open `/g/support/reports`. **Expect** a Dashboard tab, selected, next to List.
2. Add three tiles: a bar chart on the parameterised report with `days = 14`, a number tile, a table tile. **Expect** each to show "Waiting for first refresh", then a result after the refresh job runs.
3. Try saving a tile with the required parameter empty, then with `abc`. **Expect** a message naming the parameter; no tile saved.
4. Drag tiles into a new order; reload. **Expect** the order kept.
5. As `tomas`, open the dashboard. **Expect** all three tiles with "Refreshed N min ago", no add/edit/share/refresh controls, and — in the server log — no report execution for this page load.
6. As `tomas`, call a manager endpoint directly (for example `POST /g/support/reports/dashboard/tiles`). **Expect** 403.
7. As a user outside the group, request `/g/support/reports/dashboard.json`. **Expect** the same 404 as for `/g/no-such-group/reports/dashboard.json`.
8. As `maya`, use Refresh now twice within a minute. **Expect** the second to be refused.
9. As `maya`, mark `tomas` as report manager; as `tomas`, reload. **Expect** manager controls. Unmark; **expect** them gone.

### 2. "Other reports" tile (FR-012)

1. As `maya`, add a tile from **Your other reports** (the `leads` report). **Expect** the picker to warn that only people who can open the report will see it and that it cannot be shared outside.
2. As `tomas` (not in `leads`), open the dashboard. **Expect** a "restricted" placeholder with no title and no data.
3. As `maya`, open that tile's Sharing panel. **Expect** share link and embedding unavailable.

### 3. Taking access away (US2)

1. For one `support` tile create: a share link, an embed (see scenario 6), a self-subscription as `tomas`, and a team subscription with one external address as `maya`.
2. As admin, stop sharing that report with `support`.
3. **Expect**, immediately: the tile shows "no longer available" with no data; the share address and embed address show the neutral "not available" page; running the delivery job sends nothing for that tile.
4. Share the report with `support` again and run the refresh job. **Expect** the tile, the same share address and the same embed address to work again.
5. Remove `maya`'s manager standing (make another member owner first, then demote `maya`). **Expect** her share link, embed and team subscription to stop at once and to appear under suspended items for the new owner; reinstating one makes the new owner its creator and it works again.
6. Remove `tomas` from the group. **Expect** his subscription gone and his manage address showing "not found".
7. As admin, edit the report so the tile's saved parameter is no longer valid; run the refresh job. **Expect** "needs attention" for managers and no stale data on any surface.

### 4. Subscribe yourself (US3)

1. As `tomas`, subscribe to a tile: every weekday, a time two minutes ahead, your timezone, Table + CSV.
2. Run the delivery job after that time. **Expect** one personal message from the system user with subject `[<site title>] <tile title> — <date>`, a table, the refresh time, a CSV, and a Manage this subscription link.
3. Run the delivery job again. **Expect** no second message.
4. Open the manage link; pause; run a due delivery. **Expect** nothing sent. Resume, change the format to Table. **Expect** the next delivery without CSV.

### 5. Team subscription and outside recipients (US4)

1. As `maya`, create a monthly dashboard subscription with `tomas` and two external addresses.
2. Force delivery (set the recipients' next delivery time to the past in the console, run the job). **Expect** a personal message for `tomas`, an email for each address listed in Admin > Emails > Sent, and no "other reports" tile in the emails.
3. Open one external recipient's manage link in a signed-out browser. **Expect** schedule and that recipient's settings only — no data, no other addresses.
4. Fetch the manage link with `curl` several times. **Expect** nothing to change.
5. Change one character of the code. **Expect** the neutral "not found" page.
6. Use Add a colleague. **Expect** a confirmation email to the colleague and no delivery to them until they confirm with the button; after confirming they have their own manage link, and `maya` sees the addition with who added it.
7. Add external addresses up to the limit. **Expect** the next one refused with a clear message.

### 6. Share link (US5) and embed (US6)

1. As `maya`, create a share link with a 7-day expiry. **Expect** an acknowledgement step, then an address under `/reports/share/`.
2. Open it signed out (also with `login_required` on). **Expect** title, result, refresh time and Download CSV; nothing about the group or other tiles; response headers `Cache-Control: no-store`, `X-Robots-Tag: noindex, nofollow`, `Referrer-Policy: no-referrer`.
3. Rename and resize the tile, reorder the dashboard. **Expect** the link to keep showing the tile.
4. Revoke it. **Expect** the neutral page, byte-identical to the page for a made-up code.
5. With no host under Admin > Customize > Embedding, open the Sharing panel. **Expect** Allow embedding unavailable with an explanation.
6. Add a host, turn on Allow embedding, and place the snippet in a page served from that host. **Expect** the tile, signed out. Check the embed response: `Content-Security-Policy` contains `frame-ancestors` with exactly the listed hosts.
7. Serve the same page from another host. **Expect** the browser to refuse to display the frame.
8. Add `?scheme=dark` to the address. **Expect** the dark scheme.
9. Turn embedding off and on. **Expect** a new snippet; the old address shows the neutral page.

### 7. Export and import (US7)

1. As `maya`, export. **Expect** `support.dcdashboard.json` with tiles and report definitions and nothing about links, embeds, subscriptions or people (see [contracts/dashboard-file.md](./contracts/dashboard-file.md)).
2. Edit the file: change one tile's SQL to something new. As `maya`, import it. **Expect** a confirmation listing that tile as waiting for an admin and the others as ready, plus what will be removed.
3. Confirm. **Expect** the changed tile as "waiting for report", no new report in the admin list, no execution of the new SQL in the server log, a personal message to admins, and one pending proposal showing the full SQL, `maya` and `support`.
4. As admin, approve. **Expect** a report owned by the admin, labelled `imported-dashboard`, shared with `support`; the tile refreshes.
5. Repeat with another edited file and reject. **Expect** the tile marked declined.
6. Import a file with a bad parameter value, an unknown key, `"version": 2`, or 25 tiles. **Expect** a message naming the tile or rule and an unchanged dashboard.

### 8. Feature off (FR-001)

Turn `data_explorer_dashboards_enabled` off. **Expect** `/g/support/reports` to look as it did before the feature, every address from the scenarios above to answer 404, and the refresh and delivery jobs to do nothing. Turn it on again; **expect** tiles, links and subscriptions to resume.

## Measuring the success criteria

| Criterion | How to check |
|---|---|
| SC-001 | Time `GET /g/support/reports/dashboard.json` with 12 tiles (table tiles with card columns included) over 100 requests; p95 < 400 ms |
| SC-002 | The "no execution on read" request spec |
| SC-004 / FR-021 | Create 250 tiles across groups; observe at most 200 refreshes per 15 minutes, oldest first |
| SC-005 | Schedule 100 recipients for the same minute; all personal messages and emails created within 10 minutes |
| SC-006 / SC-007 | Scenario 3; checks are live, so the effect is immediate |
| SC-008 | Scenario 7 steps 3–5, plus the import service specs |
| SC-009 | Codes are 256-bit; per-IP limit observed by issuing 31 requests in a minute |
