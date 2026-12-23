# Quickstart: Report Dashboards Validation

Run these scenarios after implementation to validate the end-to-end feature. They assume the site has the Data Explorer plugin loaded and the implementation has added the targeted specs listed below.

## Prerequisites

1. Enable the Data Explorer plugin and `data_explorer_dashboards_enabled` in site settings. Keep the dashboard setting off for the disabled-feature check.
2. Create a group with an owner, a designated report manager, an ordinary member, and a non-member. Create a second group for cross-group report selection.
3. As a site admin, create reports shared with the dashboard group and a report shared with the second group. Include a report with required/enum parameters and one returning users, topics, posts, badges, or groups.
4. Configure one administrator-approved `EmbeddableHost` for the embed scenario and leave another host unapproved.
5. Set the tile and email-recipient limits low for boundary scenarios, then restore defaults (`24` and `10`) after validation.

## Validation scenarios

### A. Dashboard load and snapshots

1. With dashboards disabled, confirm the existing Group > Reports experience remains available without the dashboard tab.
2. Enable dashboards, create a dashboard with 12 tiles, and refresh their results once.
3. Load Group > Reports as a member. Confirm Dashboard is selected, List remains reachable, every tile appears in configured order, and title/result/visualization/refresh time are present.
4. Inspect request/job instrumentation or a focused request spec to confirm page load makes no `DataExplorer.run_query` call. Measure 12-tile response/render performance against the spec's 400 ms p95 target under representative local load.
5. Confirm the related-item tile uses the existing query result representations. Confirm missing, empty, stale, and failed snapshots have distinct states.
6. Confirm a non-member cannot retrieve dashboard JSON or HTML and a viewer cannot change saved parameters.

### B. Manager actions and parameter checks

1. As owner, assign a current member as manager. As that manager, add reports available through the dashboard group and the other group; verify source group is recorded.
2. Try invalid/missing parameter values, invalid enums, a duplicate query, each unsupported visualization/size, and a tile beyond the configured limit. Confirm the request is rejected without changing the saved dashboard.
3. Confirm ordinary members cannot manage tiles or edit report SQL; managers still cannot use admin query create/update routes.
4. Remove the selected report's access or hide/delete the report. Confirm the tile result is unavailable immediately and no later share/embed/delivery exposes it.
5. Remove the manager's dashboard assignment. Confirm manager actions fail and their active group shares are revoked.

### C. Refresh behavior

1. Advance the test clock until a tile is stale and run the scheduled refresh path. Confirm a successful snapshot and timestamp update without a page-view query.
2. Trigger a manual refresh twice within one minute. Confirm the second request is rate-limited and does not enqueue duplicate work.
3. Cause a refresh failure. Confirm viewers see a safe failure state and no raw SQL, stack trace, or sensitive error payload.

### D. Subscriptions

1. Create a member subscription and a manager-created subscription with an account and email-only recipient. Exercise daily, weekday, weekly, and monthly schedule calculations in the selected timezone.
2. Trigger due delivery. Confirm account delivery is a PM, email-only delivery is email, dashboard order is preserved, charts become tables, and CSV is attached for CSV formats.
3. Verify skip-when-empty suppresses only the corresponding empty occurrence. Confirm recipient-specific pause, resume, format/time changes, unsubscribe, and adding an email colleague within the configured cap.
4. Open one email-only recipient's manage link, mutate that recipient only, and reopen the same URL after simulating a rewritten query string. Confirm another recipient's settings are unchanged.
5. Remove an account recipient from the group and confirm future deliveries are suppressed.

### E. Public links and embedding

1. Create a tile share with default expiry. Open it signed out and confirm title, latest result, refresh time, and CSV. Change the dashboard order/title/size and report definition; confirm the same link still identifies the same tile.
2. Revoke and expire links; confirm neither HTML nor CSV returns results afterward.
3. Enable embedding and load its snippet from the approved host in light and dark schemes. Confirm an unapproved host and a disabled tile return no tile data, and signed-in group members receive the Open in Discourse link.

### F. Export/import atomicity

1. Export a dashboard and verify layout, settings, parameters, and definitions are present while subscriptions, recipients, snapshots, and tokens are absent.
2. Import into a destination group with an identical report and a missing report. Confirm the identical name+SQL definition is reused, the missing definition is created without manager SQL-edit permission, and all tile settings/order are restored after confirmation.
3. Preview a malformed/invalid file and a file with an invalid later tile. Confirm itemized errors and no writes. Force a persistence failure during commit and verify both new report rows and dashboard changes roll back.

## Targeted automated commands

Once implementation adds the corresponding specs, run from the repository root:

```bash
bin/rspec plugins/discourse-data-explorer/spec/requests/dashboard_spec.rb
bin/rspec plugins/discourse-data-explorer/spec/services/dashboard_import_spec.rb
bin/rspec plugins/discourse-data-explorer/spec/jobs/dashboard_delivery_spec.rb
bin/qunit plugins/discourse-data-explorer/test/javascripts/acceptance/group-reports-dashboard-test.js
```

The test paths are planned implementation locations, not files present before the implementation phase. Add coverage for authorization, stale snapshot invalidation, token revocation, and transaction rollback alongside the happy paths.

