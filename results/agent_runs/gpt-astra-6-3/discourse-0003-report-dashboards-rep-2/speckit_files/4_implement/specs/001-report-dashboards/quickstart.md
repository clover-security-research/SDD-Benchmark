# Validation after implementation

Use a disposable configured Discourse development checkout with PostgreSQL, Redis, a job worker, captured outbound email and two HTTPS parent origins. From repository root run the following, starting the servers in separate terminals.

```sh
bin/rails db:migrate
RAILS_ENV=test bin/rails db:migrate
bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/rails server
bin/ember-cli
```

Enable Data Explorer. Create Support and Leads, a Support owner, a dual-group manager and a Support-only member. Share one parameterized report with Support and one with Leads. Prepare empty and failing reports. Use test clock control in job specs for due times and inspect captured PMs and mail.

1. Verify List and recurring automation with dashboards off. Enable data_explorer_dashboards_enabled. Appoint the manager and publish three tiles including a Leads result. Check invalid choices and stranger access fail. Resize and reorder, reopen as member and verify fixed results without direct Leads access. Check pending, failure and age. Race two refresh requests within one minute and expect one acceptance.
2. Create personal and team deliveries, link and embed. Pause a worker after query execution, withdraw its original grant and resume. Expect no publish, download or delivery even with another grant. Repeat with demotion, membership removal, last destination grant removal and flag disablement. Verify independent member rights and [state transitions](data-model.md).
3. Advance across Friday through Monday at 08:30 Europe/Madrid, both clock transitions and month start. Verify one PM per eligible weekday and five separate monthly emails. Compare 101-row input against 100 displayed rows and complete CSV. Retry the same tick, test empty versus failed packs and follow a redirected control URL signed out. Pause, resume and unsubscribe one recipient. Race additions at nine external recipients and verify ten including paused. Lower both limits and verify existing records survive.
4. Open share and CSV signed out before and after edits, expiry and revocation. Embed with blocked cookies on approved and unapproved hosts, then remove approval. Verify direct navigation fails and no restricted cards leak.
5. Transfer the [example format](contracts/dashboard.md) between sites with one exact match and one preapproved missing report. Cancel preview, tamper with SQL and submit invalid parameters separately. Compare database counts and layout before and after each failure. Confirm valid import twice and check reuse, tag, history, retired links and fresh results.
6. Under representative partner traffic measure open-to-visible p95 for 12 populated tiles below 400 ms and instrument QueryRunner to verify zero calls on opens. Queue 201 stale tiles and verify the oldest 200 precede overflow. Compare four weeks before and after adoption at Lumen for at least 50% fewer manual runs per active viewer alongside tile views. Compare monthly admin request hours with prior month for at least 80% reduction. Record independent completion and sign-off from all four partner leads and reconcile each due occurrence against receipts.

## Release evidence

Keep the site setting off until the trial evidence below is available. No partner traffic, historical usage records, admin time sheets or partner attestations were supplied with this checkout.

| Criterion | Collection method | Result |
| --- | --- | --- |
| SC-01 | Use a 12-tile group with representative traffic. Record sample size, p95 in milliseconds and execution count on open. | Partner measurement pending |
| SC-02 | Freeze the Lumen report set at adoption. For each four-week window divide interactive runs of those reports by distinct active viewers over that whole window. Count impressions separately. | Both windows pending |
| SC-03 | Compare recorded recurring-report support hours in the month before adoption with the first complete month after adoption. | Both time sheets pending |
| SC-04 | Record partner, lead, workflow, completion date, intervention count and confirmation independently for each pilot. | 0 of 4 confirmations available |
| SC-05 | Compare due local dates per recipient with occurrence status and PM topic or email log IDs. Review pending and uncertain records against transport receipts before any manual retry. | Partner reconciliation pending |

Use `DiscourseDataExplorer::DashboardMetrics.week(group_id, start)` for weekly diagnostics in the relevant site context. Do not sum weekly distinct viewers or average percentiles across weeks. Record a reduction as `100 * (before - after) / before` only when the denominator is positive. Keep the baseline collection period separate from the enabled pilot. Use existing interactive run records for the pre-adoption baseline if available.

For rollback disable `data_explorer_dashboards_enabled`. Verify dashboard, share, embed, control and private file requests stop returning data, queued work stops and the group List and existing automation continue. Preserve configuration and receipts for investigation.

### Local verification on 2026-12-25

The plugin non-system suite passed 842 examples with seed 20752. The standalone browser suite passed all 155 QUnit tests. The migration smoke check covered applying and reverting the dashboard migrations. The isolated PostgreSQL test databases used a real-array domain for unrelated half-vector columns because the vector extension was unavailable. No dashboard tables use that type.

Local tests cover a populated 12-tile request without report execution, withdrawal during execution, private file access, duplicate delivery attempts and persisted PM and email receipts. These fixtures cannot establish partner latency, adoption or support hours.

Use `DiscourseDataExplorer::DashboardMetrics.window(group_id, start, finish)` for a half-open date range. It returns group-wide p50 and p95, impressions, interactive runs, distinct dashboard viewers and runs per viewer. A zero-viewer window has no ratio. For SC-02 restrict the raw run events to the frozen query IDs and use comparable active viewer records from both periods. Dashboard events alone cannot reconstruct a disabled-period baseline.

The final focused run passed 36 examples including two Chromium system tests. The withdrawal matrix is split across system, request, job and service examples so that in-flight execution and transport receipts can be asserted directly. The system test removes access while an occurrence is pending and verifies that retry produces no receipt. Lint passed. A separate manual keyboard, mobile and light/dark visual review remains outstanding.
