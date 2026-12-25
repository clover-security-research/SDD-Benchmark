# Quickstart: Report Dashboards validation

**Feature**: `001-report-dashboards` | **Plan**: [plan.md](plan.md) | **Contracts**: [management-api](contracts/management-api.md), [public-pages](contracts/public-pages.md), [export-file-v1](contracts/export-file-v1.md)

A run guide for proving the feature works end to end. Implementation details belong in `tasks.md` and the implementation phase.

## Prerequisites

- A development checkout of this repository on branch `001-report-dashboards`, with dependencies installed (`pnpm install`, `bundle install`).
- Local PostgreSQL and Redis running, and the Discourse dev server available.
- Test users: an admin, a group owner, a group manager (marked via the manager grant), two group members, and one outsider.
- A group with at least two shared reports. One report must declare a required date parameter. A second group must hold a report not shared with the first group (for the locked-tile case).
- At least one `EmbeddableHost` entry for a test intranet host, and one host not on the list.

## Setup

```bash
bin/rake db:migrate
bin/rails runner 'SiteSetting.data_explorer_enabled = true; SiteSetting.data_explorer_dashboards_enabled = true'
```

Plugin tests (to be created during implementation):

```bash
bin/rspec plugins/discourse-data-explorer/spec/requests
bin/rspec plugins/discourse-data-explorer/spec/lib/dashboards
bin/rspec plugins/discourse-data-explorer/spec/jobs/scheduled
bin/qunit plugins/discourse-data-explorer/test/javascripts/acceptance
bin/qunit --filter "dashboard"
```

Lint the changed files before handoff (CLAUDE.md):

```bash
bin/lint --fix --recent
```

## Scenarios

Each scenario lists the spec reference it proves and the expected outcome. Use the management API contract for request details.

### 1. Dashboard is the default view (US1.1, FR-001)
1. Sign in as a group member and open **Group > Reports**.
2. Expected: the Dashboard view is shown, the List view is available beside it.
3. Turn the setting off. Expected: the Reports page is exactly as before.

### 2. Stored results only, no report run (US1.2, FR-007, SC-001, SC-002)
1. Build a dashboard of 12 tiles whose results were refreshed in the last 15 minutes.
2. Enable query logging for the report SQL, then open the dashboard. Expected: every tile shows its stored result with "Refreshed N min ago", and no report SQL executes.
3. Measure the dashboard request. Expected: p95 under 400 ms over repeated loads.

### 3. Locked tile for a viewer outside the report's groups (US1.3, US2.5, FR-008)
1. As a manager of group A, add a tile from a report shared only with group B.
2. Sign in as a group A member who is not in B. Expected: the tile shows a locked placeholder with no title or result.
3. Sign in as a member who is in B. Expected: the title and result show.

### 4. Manager builds a tile; validation names the parameter (US2.1, US2.2, FR-004)
1. As a manager, open **Add tile**. Expected: two sections, "shared with this group" and "openable through your other groups".
2. Add a tile from the required-date report without a date. Expected: rejected, with a message naming the parameter.
3. Add a valid tile, move it, and reload. Expected: layout and saved params persist.
4. As a regular member, attempt to add, edit, remove, move or refresh. Expected: refused (US2.4).

### 5. Tile limit (US2.3, FR-002, FR-050)
1. Fill a dashboard to 24 tiles. Add a 25th. Expected: refused with a message stating the limit.
2. Set `data_explorer_dashboard_max_tiles` to 3 and repeat with 4 tiles. Expected: refused at the new limit.

### 6. Manual refresh rate limit (edge case, FR-006)
1. As a manager, refresh one tile twice within a minute. Expected: second request returns 429 with the time the next refresh is allowed.

### 7. Failed refresh keeps last good result (edge case)
1. Make a tile's report exceed the timeout (use a deliberately slow test query). Trigger refresh.
2. Expected: the tile keeps its previous result and refresh time, and shows the failure time.

### 8. Removing a report from a group stops every channel at once (US3.1, FR-014, SC-003)
1. Share one report with a group. Create a tile, a recurring subscription, a share link and an embed for it.
2. Remove the report from the group.
3. Check each channel, before any scheduled run:
   - Dashboard: tile shows unavailable; no result.
   - Share link page: "no longer available".
   - Embed page: tile not rendered, or unavailable.
   - Subscription: send-now returns nothing for that tile, and the manager is told why (US3.2).

### 9. Leaving the group and losing manager status (US3.3, US3.4, FR-015, FR-016)
1. A member leaves the group. Expected: dashboard and subscriptions to the group's tiles are no longer visible or delivered.
2. A manager loses manager status. Expected: their share links stop working; their team subscriptions show paused, not deleted, and a current manager can resume them.

### 10. Tile creator no longer has access (US3.5, FR-017)
1. Remove the creator's access to the report. Expected: the tile's stored result is hidden for everyone until a current manager re-saves the tile.

### 11. Member subscription and schedule (US4.1, US4.2, FR-018, FR-023)
1. As a member, subscribe to a tile every weekday at 08:30 in a chosen timezone, Table + CSV, with skip-when-empty on.
2. Run the scheduled dispatch with a fixed clock at the local time. Expected: a PM from the system account with the table and CSV attachment and a Manage this subscription link.
3. Make every tile return no rows and run again. Expected: no message sent.

### 12. Dashboard subscription content and visibility (US4.3, FR-021, FR-022)
1. Subscribe to the whole dashboard as a member who cannot see one tile. Expected: delivery includes all visible tiles in dashboard order, and excludes the locked tile and any related object the recipient cannot see.

### 13. Team subscription with external recipients (US5.1, US5.2, FR-019, FR-025, FR-026)
1. As a manager, create a monthly subscription with five external addresses plus group members. Expected: created.
2. Add an eleventh external address. Expected: refused.
3. Each external address receives an email on schedule (logged in the email log, FR-053).
4. Open the manage link from one email, signed out. Expected: schedule and recipient options show.
5. Add a colleague. Expected: added to the same subscription and counted toward the limit; the colleague receives the next delivery.
6. Add the same colleague again, or a current group member. Expected: refused.
7. Pause the recipient. Expected: nothing sent to them; others still receive.
8. Compare the manage link in two deliveries to the same recipient. Expected: identical.

### 14. DST behaviour (edge case)
1. Schedule for 02:30 local on a DST changeover day. Run dispatch across the change. Expected: runs once, at the next valid instant on the spring-forward day, and never twice on fall-back.

### 15. Share link (US6.1 to US6.4, FR-028 to FR-032, FR-040)
1. As a manager, create a share link with 30-day expiry. Open it in a signed-out browser. Expected: title, result, refresh time and a working Download CSV link.
2. Rearrange, rename and resize the tile, and let an admin edit the report. Reopen the link. Expected: same tile.
3. Revoke it from the Sharing panel. Expected: the page says the link is no longer available.
4. Make a tile's result include a user or topic hidden from signed-out visitors, then try to create a share link. Expected: refused with the reason.

### 16. Embed on the intranet (US7.1 to US7.4, FR-033 to FR-038)
1. Turn on Allow embedding for a tile. Copy the snippet.
2. Load the snippet on the allowed intranet host while signed out. Expected: the tile renders with no login prompt.
3. Load it on a host not on the list. Expected: the tile does not render. The browser console shows a frame-ancestors violation.
4. Load with `scheme=dark`. Expected: dark colors.
5. Turn embedding off, reload. Expected: the tile no longer renders.

### 17. Export and import between sites (US8.1 to US8.5, FR-042 to FR-048)
1. As a manager, export a three-tile dashboard. Expected: `<group>.dcdashboard.json` with layout, tiles and report definitions.
2. On a second site, import the file. Expected preview lists tiles, one attaches to the existing report (same name and identical SQL), two are marked to be created pending.
3. Confirm. Expected: the two new reports are not shared with any group and show "waiting for admin approval". No tile result shows for them.
4. As an admin, approve one report and share it with the group. Expected: its tile refreshes and shows a result.
5. Import a file where one tile fails a parameter check. Expected: nothing imported, and the message names the failing tile.

### 18. Activity log (FR-052, FR-054)
1. Perform each logged action (tile created or removed, subscription created or removed, share link created or revoked, embedding on or off, dashboard imported).
2. Expected: each appears in the group's activity log with the acting user. Actions taken from manage or share links are recorded with the recipient or anonymous source, not a user account.

### 19. Refresh capacity (FR-051)
1. Make more tiles due than the window allows (set `data_explorer_dashboard_refresh_limit_per_window` low for the test). Expected: the oldest results refresh first; the rest in later windows; displayed ages match actual refresh times.

### 20. Two managers at once (edge case, research R18)
1. Load the same dashboard in two sessions. Save a layout in the first, then save in the second with the old version. Expected: the second is rejected as "layout changed" and reloads.

## Done when

- Scenarios 1 to 20 pass on a local site.
- The plugin test commands above pass.
- `bin/lint --fix --recent` reports no remaining issues.
- Open items from [research.md](research.md) (the verification list) are either confirmed or escalated as the research file says.
