# Validation Guide: Report Dashboards

Run after implementation in a bootstrapped Discourse development checkout with PostgreSQL, Redis, browser test dependencies and the repository-pinned Ruby, Node and pnpm. Use development and test databases with the bundled Data Explorer plugin and a local mail capture service for external deliveries.

From repository root:

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
bin/dev
```

Run server and browser coverage in a separate terminal:

```sh
bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test/javascripts
```

## Fixtures

Enable Data Explorer and the dashboard setting. Create an admin, a group owner, a designated manager, a regular member and an outsider. Share two reports with the destination group, including one with typed required parameters and one with restricted entity references. Share a third report only with another group the manager can access. Approve external distribution for one destination report. Configure an HTTPS embedding host with an allowed path and use an independent unlisted host.

## Scenarios and expected outcomes

1. **Build and read.** Open Reports as the owner, designate a manager, and add tiles using different sizes and visualizations. Reorder and read as a member. Confirm pending becomes ready after refresh, List and manual run still work, and editing as a member is denied. Check both an invalid parameter and a cross-group-only report are rejected. With 12 ready tiles under representative beta load, record p95 load latency and trace zero Data Explorer executions from reads.
2. **Refresh and revoke.** Request a manual refresh twice within one minute and verify only one is accepted. Simulate a report or parameter revision and a refresh failure. Verify old-version data is suppressed and a same-version prior result survives a transient failure. Remove the destination share or creator authority and immediately check authenticated views, public views and CSV, embeds, recipient controls and due delivery. Restore authority and verify retired external grants stay retired.
3. **Schedule delivery.** Create a weekday Europe/Madrid tile PM and a monthly dashboard email using mixed result availability. Advance time in job specs rather than waiting on the calendar. Verify formats, subject, freshness, dashboard order, empty-result rules, DST gap/overlap and retry behavior. Open a rewritten management URL and verify the GET changes no preferences. Confirm a change by form submission and exercise duplicate addresses, the cap and inviter loss. Check account removal denies subsequent PM CSV fetches.
4. **Share and embed.** As a manager issue a share, open it signed out, rename and reorder the tile, then revoke it and verify page and CSV fail. Embed on the allowed HTTPS page and verify both schemes, then test a forbidden path, unlisted host, stripped referrer and direct navigation. Exercise the signed-in member link.
5. **Move the dashboard.** Export and preview on a second development site with an equivalent and authorized report. Confirm and verify order, layout and parameters are preserved. Check old tile grants and subscriptions stop and dashboard subscriptions follow the replacement. Repeat with an invalid tile and verify zero mutations. Exercise admin creation of a missing definition and manager rejection of the same case.
6. **Disable and inspect.** Disable dashboards while work is queued and confirm reads, refresh and delivery stop while legacy recurring PM automation and manual reports still work. Check group history actor attribution and channel-specific delivery outcomes, then re-enable and check normal use.

See the [interface contract](contracts/dashboard.md) for endpoint expectations and the [data model](data-model.md) for state transitions. Collect first-attempt completion, comparable pre-beta run counts and recurring-report support hours during partner validation.
