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
