# Validation Guide — Report Dashboards

Run from the Discourse repository root after implementation. Use the repository's Ruby, Node and pnpm versions, local PostgreSQL and Redis, a working Discourse development site, an email capture inbox and a second local site for transfer. For the embed exercises use separate HTTPS origins for Discourse, an allowlisted intranet with its proof integration, and an unapproved host. Use synthetic report results and recipient addresses.

```sh
bundle install
pnpm install --frozen-lockfile
bin/rake db:migrate
bin/rails server
```

Run the site's normal Sidekiq process for interactive delivery and refresh, or use a controlled clock and drain jobs in automated tests. Run the plugin regression tests with:

```sh
bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test/javascripts
```

## Dashboard and refresh

1. Create two groups, an owner, an appointed member manager, a reader and an outsider. Grant one report to the destination group and another to the second group of which the manager is a member. Enable Data Explorer and leave dashboards off. Verify Reports List, manual runs and recurring automation continue.
2. Enable dashboards and verify Dashboard defaults, including when empty. Add tiles with each visualization and supported size. Reorder with pointer and keyboard. Attempt invalid parameters, a cross-group save before the admin grant, a concurrent reorder and a save over the tile limit. Check the reported errors and unchanged layout.
3. Observe pending before the first background run. Verify refresh throttling, oldest-first bounded dispatch, then result ages and filtered cards/CSV as reader and admin. Change parameters or SQL and verify old results disappear. Force refresh failure and verify last compatible result age and failure status. Record 12-populated-tile browser p95 and query runner counts.

## Delivery and publication

1. Deliver a weekday 08:30 Europe/Madrid tile PM with Table + CSV, and a first-of-month dashboard email. Verify subject, age, order, 100-row table cap, attachments and delivery histories. Exercise a spring-forward gap, a repeated fall-back time, stale refresh, empty skip and an overlapping worker retry.
2. Reopen a rewritten Manage URL and simulate a scanner GET. Verify no mutation on GET and per-recipient changes only. Invite within the normalized cap, confirm explicitly, and verify expired or withdrawn invitations release capacity and removed recipients lose management access.
3. Open share page and CSV signed out. Rename, resize, reorder and edit the report and verify stable identity, current results and counts. Verify expiry/revocation and direct privileged-object identifiers do not leak in CSV or card output.
4. Render a signed-out embed on the approved host in light and dark. Test direct navigation, missing proof, copied snippet, replay, unapproved host and approved frame nested inside an unapproved top page. Verify no data in unauthorized HTTP response bodies. Check recognized member link behavior.
5. Remove membership, manager role, report grant and feature enablement independently. Test dashboard load, CSV, share, embed, pending refresh publication and queued delivery. Regrant permissions and verify retired publishing does not revive. Inspect group history and delivery logs.

## Transfer and beta

Export and import on the second site with matching reports. Verify layout and saved parameters, then try unsupported version, missing/ambiguous report, invalid parameter, stale preview and over-cap file. Confirm atomicity and actor logging. Exercise admin opt-in creation/grant, full-definition export denial, retirement of replaced tile shares/subscriptions and continuation of group-level subscriptions. Compare beta signals and first-attempt completion against the targets in [the feature specification](spec.md).

## Beta measurement schedule

Schedule measurements when participating teams have confirmed access and assigned participants. Before enabling dashboards, capture each team's monthly admin time spent on recurring-report requests and Lumen's manual group-report run counts for the reports in the beta dashboards. Use a beta window of equal length, then compare the same reports and monthly admin effort. Record the numerator and denominator for first-attempt, unassisted workflow completion by role. Record the site, dates, participant count and sample size with each result. Avoid storing report values or recipient credentials in the measurement notes.

The working-tree implementation has no participating beta site or baseline dataset attached. The measured outcomes remain pending until the teams participate.

1. Before enabling the beta, record the previous month of baseline admin effort and manual runs for the selected group reports.
2. On the first day of each team's beta, run the assigned workflows and record first-attempt completion before offering help.
3. During the beta, collect the weekly group viewer count, tile impressions, manual runs and visible-result latency from the site-local dashboard metrics.
4. After one month, compare the same teams and reports with their baseline. Record p95 for the 12-populated-tile workflow under representative traffic.

## Local verification

A local Chromium run opened a dashboard with 12 populated one-row tiles 20 times from the group's Members view after warming the app. The p95 from route entry to visible results was 239 ms, and opening the dashboard executed zero reports. The schema dump check and a two-database isolation test also passed. This sample uses disposable PostgreSQL and Redis instances with synthetic data.

The 832 non-system RSpec examples and 150 QUnit tests passed. Focused system reruns covered signed-out embedding, legacy bookmarks, and the Manage Reports link.
