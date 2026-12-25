# Quickstart: Report Dashboards validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide shows how to run the feature and check its main outcomes. It describes steps and expected results only. Implementation lives in `tasks.md` and the code.

## 1. Prerequisites

- A Discourse development checkout with the database and Redis running, and dependencies installed (`pnpm` for JavaScript, `bundle` for Ruby, using `bin/` helpers).
- The `discourse-data-explorer` plugin enabled, and `data_explorer_enabled` on.
- Migrations applied: `bin/rake db:migrate`.
- An admin account, a group with at least one owner, and a second group member who is not a manager.
- At least two Data Explorer reports shared with the group. One should have a required date parameter and one should use a list parameter.

## 2. Enable the feature

1. As admin, set `data_explorer_dashboards_enabled` to on.
2. Expected: **Group > Reports** opens on a **Dashboard** tab, and the **List** tab is still available.
3. Set it back to off.
4. Expected: the Dashboard route and all dashboard endpoints return 404, and **Group > Reports** behaves as it does today (FR-043).

## 3. Build and read a dashboard (User Story 1 and 2)

1. As the group owner, open **Add tile**. Expected: the picker shows **This group's reports** and **Your other reports** (FR-003).
2. Add a bar chart tile from a group report with a required date parameter, leaving the parameter blank. Expected: the save is refused and the message names the parameter. Nothing is saved (FR-016).
3. Enter a valid date and save. Expected: the tile appears with "Not refreshed yet" until the next background refresh, and no report runs in the browser when the dashboard loads.
4. Wait for a refresh cycle (about 5 minutes in development, or run the refresh job manually). Expected: "Refreshed N min ago" appears, and the page loads without any report run (SC-002).
5. As a group member who is not a manager, open the dashboard. Expected: all tiles are visible, and no add, edit, move or remove controls appear (US2 AC5).
6. As that member, call the tile-create endpoint directly. Expected: 403 (FR-015).
7. Add 24 tiles as the owner, then try a 25th. Expected: refused with the limit in the message (US2 AC3).
8. Press **Refresh now** on a tile, then press it again within one minute. Expected: the second request returns 429 with a retry time (US2 AC4).
9. As a non-member of the group who is not an admin, request the dashboard. Expected: refused the same way the group's reports are refused today (US1 AC5).

## 4. Access removal works everywhere at once (User Story 3)

Set up one tile with a subscription, a share link and an embed (see sections 5 and 6), then:

1. Remove the report from the group. Expected: the tile disappears from the dashboard, the share page shows "no longer available", the embed returns 404, and the next delivery skips the tile (SC-003).
2. Restore the report to the group. Expected: the tile comes back, and the share link and embed work again without any further action.
3. Remove the tile's creator from the report managers. Expected: the tile is suspended and shows "Needs a manager". A second manager saves the tile, and it refreshes again (US3 AC5, FR-010).
4. Remove a group member from the group. Expected: no further delivery reaches that member (FR-013, US3 AC6).

## 5. Share a tile (User Story 5)

1. As a manager, open a tile's **Sharing** panel and create a share link with a 7-day expiry. Expected: a link of the form `https://<site>/reports/share/<token>` is shown.
2. Open the link in a signed-out browser or with `curl`. Expected: the tile title, the stored result, "Refreshed N min ago" and a **Download CSV** link. Expected status 200.
3. Download the CSV. Expected: a CSV file with the stored rows, and the view count is unchanged (research R12).
4. Rename the tile and load the link again. Expected: the same tile is still shown (FR-032).
5. Revoke the link. Expected: the page shows the revoked message with status 410 and no result (FR-030).
6. Create a link, then change its expiry in a test to a past time. Expected: an expired page with status 410 and no result.

## 6. Embed a tile on an allowed host (User Story 7)

1. In **Admin > Customize > Embedding**, add a test host, for example `intranet.example.org`.
2. As a manager, turn **Allow embedding** on for a tile. Expected: the Sharing panel shows the iframe snippet with no token (FR-034).
3. Put the snippet on a test page served from the listed host. Open the page signed out. Expected: the tile's latest result is shown.
4. Put the snippet on a page served from an unlisted host. Expected: the browser does not show the tile.
5. Request the embed URL directly with no embedding page. Expected: 404 with no tile content (FR-035).
6. Request the embed URL with `scheme=dark`. Expected: the dark palette is used (FR-036).
7. Turn **Allow embedding** off, then reload the test page. Expected: the tile no longer shows (US7 AC6).

## 7. Subscriptions and delivery (User Story 4)

1. As a member, subscribe to a tile on a weekday schedule in Table + CSV format. Expected: the subscription is created and the next delivery time is shown in the member's time zone (FR-019).
2. Force the scheduled delivery job to run for that recipient. Expected: a private message from the system user with the table and CSV attached and a **Manage this subscription** link (FR-021, FR-022).
3. As a manager, add two members and two email-only addresses to a monthly dashboard subscription. Expected: all four are added (US4 AC2 limit is 10).
4. Add an 11th email-only address. Expected: refused and the message states the limit of 10 (FR-020).
5. Use the manage link from an email as a signed-out recipient. Expected: the schedule is shown, with controls for pause and resume, format and time, unsubscribe and **Add a colleague**. No sign-in is needed (FR-025, SC-008).
6. Use **Add a colleague**. Expected: the colleague receives the same subscription in their own delivery and gets their own manage link (US4 AC6).
7. Open the same manage link after a later delivery. Expected: the same link still works (FR-026).
8. Subscribe to a tile with **Skip when empty** and make the tile's result empty. Expected: that delivery is not sent (US4 AC4).
9. Open the manage link after removing the recipient from the group. Expected: "no longer available" and no change controls (edge case).

## 8. Export and import (User Story 6)

1. As a manager, choose **Export dashboard**. Expected: a file named `<group>.dcdashboard.json` downloads (US6 AC1). Open it and check that no emails, tokens or subscriptions are present (contracts/dashboard-file.md).
2. On a second test site, as a manager of the same group, open **Import dashboard** and upload the file. Expected: the preview lists each tile with its action, and nothing changes until you confirm (US6 AC2).
3. Where a matching report already exists and the manager can open it, expected: that tile attaches to it, with no duplicate (US6 AC3).
4. Where no report matches, as a manager, expected: the import is refused with `requires_admin`, and nothing changes (research C1). As an admin, the report is created with the admin as owner, tagged `imported-dashboard` and shared with the group (US6 AC4).
5. Upload a file with one tile whose saved parameter is invalid. Expected: nothing is imported and the message names that tile (FR-041, US6 AC5).
6. Upload a file that is not a valid dashboard file. Expected: refused with a message, and the existing dashboard is unchanged (US6 AC7).

## 9. Automated checks

Run the targeted specs first, then lint the changed files. The paths below are the ones the plan creates.

```bash
# Access rule matrix, schedule math, file format, renderer, budget
bin/rspec plugins/discourse-data-explorer/spec/lib/discourse_data_explorer/dashboards

# Services, jobs and request specs (includes SC-002 no-run checks and public page status codes)
bin/rspec plugins/discourse-data-explorer/spec/services/discourse_data_explorer/dashboards
bin/rspec plugins/discourse-data-explorer/spec/jobs
bin/rspec plugins/discourse-data-explorer/spec/requests

# UI system specs
bin/rspec plugins/discourse-data-explorer/spec/system

# Frontend components and acceptance
bin/qunit plugins/discourse-data-explorer/test/javascripts/components/dashboard
bin/qunit plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-test.js

# Lint changed files once implementation is complete
bin/lint --fix --recent
```

**Expected**: all specs pass. Specifically:

- `TileAccess` denies the tile after report removal, after creator loss of access and after a revoked link, and allows it again after restoration. Each case is tested.
- No request to any dashboard, share, embed or delivery path calls `QueryRunner` or `DataExplorer.run_query` when a stored result exists (SC-002).
- Query count for a 12-tile dashboard is fixed, not per tile (SC-001 supports the 400 ms target).
- Every public page returns the status codes in `contracts/public-pages.md`.

**Run status (T144)**: not run. The implementation environment had no Ruby, Bundler, Postgres,
Redis or Rails app, so none of the commands above, and no `bin/lint` run, has been executed. Run
them on a machine with the full stack before beta, then record the results here.

What was checked by reading the code and specs only (not executed):

- `TileAccess` denial after report removal, creator loss (manager role and group membership) and
  revoked or expired links: the code paths in `lib/discourse_data_explorer/dashboards/tile_access.rb`
  and the matrix in `spec/requests/access_removal_matrix_spec.rb` (SC-003) cover all three. Restoration
  is covered in `spec/requests/dashboard_access_removal_spec.rb`.
- No stored-result path calls the runner: `share_pages_spec.rb`, `embed_tile_spec.rb`,
  `access_removal_matrix_spec.rb` and `dashboard_performance_spec.rb` assert no `QueryRunner.run`.
- Query count: `dashboard_performance_spec.rb` and `dashboard_show_spec.rb` assert the same query
  count for 1 and 12 tiles. The absolute count is not calibrated, because it could not be measured.
- Timing (section 10): `dashboard_performance_spec.rb` has a 50-read p95 smoke check with a 400 ms
  bound. It is a CI smoke test only, not the staging measurement.
- Public page status codes: the status cases in `share_pages_spec.rb`, `embed_tile_spec.rb` and
  `subscription_manage_spec.rb` were compared with `contracts/public-pages.md`. The contract text
  and controller branches agree on reading. No request was made.

## 10. Performance check (SC-001)

In a staging copy with 12 tiles that each have a stored result of 100 rows, measure the dashboard endpoint for a member 50 times. Expected: p95 under 400 ms. This is measured across design-partner sites during beta, and this step is a pre-beta smoke check only.

## 11. Sign-off items

Before beta, confirm the decisions in [research.md](./research.md#spec-conflicts):

- C1: managers can attach to existing reports but cannot create reports from file SQL. Security owner and PM.
- C2: cross-group tiles are visible to dashboard members, per FR-011. PM and Dev Patel.
- C4: the **Open in Discourse** link is shown to all embed visitors. Check the session cookie's `SameSite` value.
- C8: export includes report SQL for managers, as FR-038 requires. Security owner.
