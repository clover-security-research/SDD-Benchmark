# Validate Report Dashboards

Run these checks after implementation in a disposable Discourse development site. Use the checkout's Ruby, PostgreSQL, Redis, Node and pnpm, an admin account, a running Sidekiq worker and a local email capture transport. For the embed scenario configure an HTTPS test intranet with the verifier described in the [interface contract](contracts/interfaces.md).

```sh
bundle install
pnpm install --frozen-lockfile
bin/rails db:prepare
RAILS_ENV=test bin/rails db:prepare
bin/dev
```

From a second shell run the plugin suites. Use frozen time in job specs for scheduled occurrences and DST transitions.

```sh
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test/javascripts
```

1. **Group dashboard.** Create Support and Leads with an owner, a delegated manager, a member and a former member. Enable Data Explorer. Share three reports with Support and a fourth with Leads only. With dashboards off, check the old List, manual runs and scheduled automation. Enable dashboards. Save a bar chart with a 14-day value, a number and a table, resize/reorder and reload as the member. Check saved order, pending state, then ages after a worker cycle. Only manual runs allow member input. Try an invalid enum, oversized title, excess tile and unshared Leads report. Each save must fail without changing the layout. Granting the destination share enables publication.
2. **Freshness and revocation.** Seed 201 eligible tiles on one test tenant and run two quarter-hour cycles. Check the 200 cap, overflow progress, tenant isolation and one-minute manual throttle. Force timeout, change SQL while a job runs and remove/regrant manager authority. Verify aged last success only for identical eligible inputs, no late write, no reuse before adoption and refresh. Remove a share and then the last share. Repeat reads, CSV, embed redemption, queued refresh and dispatch. Expect zero withdrawn content while other eligible tiles still work.
3. **Delivery.** Schedule weekdays 08:30 Europe/Madrid with Table + CSV for a member and monthly on the first for five external recipients. Run due scans twice at the same time. Check one PM/email per recipient, dates, titles, tile order, ages, 100-row preview, complete bounded attachments and personal footer links. Repeat across Saturday, short February, a skipped hour and a repeated hour. Weekly uses the chosen weekday. Monthly clamps to month end. A skipped local time runs at the first valid instant, repeated hour once. A stale tile must refresh before dispatch. Verify failure defers, all-empty skips, numeric zero delivers and no authorized tiles suppresses.
4. **Recipient control.** Open a rewritten management link signed out, preview it, then change time/format, add an assistant, pause and resume. Other recipients keep their settings. Race two additions at the address cap, repeat an addition, and submit an existing account alias. Verify quota, deduplication and membership/PM routing. Remove the account from Support before dispatch. Unsubscribe and verify that the old credential loses control. Revoke the initiating manager and verify downstream suppression.
5. **Public channels.** Open share and CSV signed out before and after a rename, report edit, successful refresh, expiry and revocation. Only successful HTML views count. Include a private topic/post and restricted profile to check all output formats. Load the iframe on the approved page in both schemes with third-party cookies blocked. Repeat on a disallowed path, on a copied page and after removing the host or disabling the tile. Only an approved verified page receives data.
6. **Transfer.** Export two tiles from staging. At the destination share one matching report and preapprove the other's exact definition for Alumni as admin. Preview as group manager and cancel, then confirm a fresh preview. Inspect the catalog, importer/tag, group activity, new order and queued refreshes. Old tile subscriptions, links and embeds retire. Dashboard subscriptions follow the replacement. Repeat with edited SQL, invalid parameters, ambiguous matches, invalid layout or version, and a concurrent dashboard edit. Expect a specific error and identical catalog/layout before and after the failed attempt.
7. **Release evidence.** Load a populated 12-tile dashboard 100 times with representative bounded results, recording browser navigation-to-render p95 and instrumenting the SQL report runner. Require p95 below 400 ms and zero report executions on opens. Check group activity for required mutations, PM history and email logs. Run partner trials with team leads completing arrangement, distribution, embed publication and preapproved transfer. At Lumen compare identical group/report sets in four-week baseline and adoption windows, gathering group manual-run counts before enablement and weekly distinct viewers afterward. Require at least 50% displaced manual runs and 80% fewer admin hours in comparable time diaries.

## Implementation verification

The populated dashboard system spec can be run with `BENCHMARK_REPORT_DASHBOARD=1`. In the disposable Discourse test site, 100 browser navigations to a dashboard containing 12 snapshots of 100 rows each measured 164.9 ms at p95. The spec also verified zero report executions on those reads. The plugin frontend built successfully and all 149 plugin QUnit tests passed.

The partner observation and Lumen comparisons in step 7 require participating leads, matched usage windows and admin time diaries. Those inputs were unavailable in the implementation checkout.

The final plugin RSpec run exercised 883 examples. Four legacy browser examples failed in that run (one editor resize timeout and three bookmark cases). All four passed on an isolated rerun with the browser wait increased to 15 seconds. The dashboard browser specs also passed with keyboard reordering and persistence covered. The 100-load benchmark measured 243.3 ms p95 in the full run. Lint passed on the changed implementation files.

The refresh dispatcher spec exercised the 200-tile ceiling and overflow on the following cycle. Request specs exercised host grant redemption, protected projections and revocation. A live two-site isolation exercise and an end-to-end HTTPS intranet test with third-party cookies disabled remain unverified.
