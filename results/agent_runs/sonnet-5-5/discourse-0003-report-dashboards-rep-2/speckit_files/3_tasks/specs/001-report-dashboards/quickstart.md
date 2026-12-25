# Quickstart: validating Report Dashboards

Prerequisites: dev environment per repo docs; `bin/rails db:migrate`; plugin `discourse-data-explorer` enabled.

1. Enable `data_explorer_dashboards_enabled` (Admin > Settings). Create a group with two reports shared to it and a member, an owner, and a second member.
2. As the owner: Group > Reports > Dashboard; add Table, Number and Bar tiles (`days = 14`); reorder; confirm the 25th-tile refusal by lowering `data_explorer_dashboard_max_tiles`. Expect tiles to show "Refreshed N min ago" after the queued job runs. (Stories 1, 2)
3. As a member: confirm no edit controls and no "Refresh now"; check request log shows no report execution on page load. (Story 1, SC-001)
4. Revocation: for each trigger (unshare report, member leaves, manager demoted) verify dashboard, a delivery, a share link and an embed stop serving. (Story 3, SC-003)
5. Subscriptions: create weekday 08:30 Europe/Madrid; run `DiscourseDataExplorer` delivery job with time travel; check PM, CSV and the identical manage link in two deliveries; open the link signed out. (Stories 4, 5)
6. Share link and embed: create link, open signed out, download CSV; add an Embedding host, load the snippet from it and from another host. (Stories 6, 7)
7. Export from site A and import on site B as manager (reports present) and admin (reports missing); try invalid files. (Story 8)

Automated checks:
```bash
bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test
bin/lint --fix <changed files>
```
Expected: all green; existing "Recurring Data Explorer result PM" automation specs unchanged and passing (FR-032).
