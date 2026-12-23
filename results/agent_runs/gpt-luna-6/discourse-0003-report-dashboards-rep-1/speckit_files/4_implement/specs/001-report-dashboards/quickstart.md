# Quickstart: Report Dashboards

Validation scenarios for implementation. Run commands from the repository root after plugin code and migrations are available.

## Prerequisites

1. Complete Discourse development setup; PostgreSQL, Redis, and background workers are available.
2. Enable data_explorer_enabled and data_explorer_dashboards_enabled. The dashboard feature setting defaults off.
3. Create a group with at least one Data Explorer query granted to it, a group owner, designated report manager, and regular member. Include queries with declared parameters and table/chart-compatible results.

## Backend validation

Run focused RSpec coverage as implementation is added:

    bin/rspec plugins/discourse-data-explorer/spec/models
    bin/rspec plugins/discourse-data-explorer/spec/requests
    bin/rspec plugins/discourse-data-explorer/spec/jobs

Expected outcomes:

- Reject unauthorized reports, invalid saved params, unsupported visualization/size, and excess tile counts.
- Members read snapshots without invoking QueryRunner; managers arrange tiles and refresh no more than once per minute.
- Removing membership, manager status, or query group grant blocks relevant dashboard, delivery, share, and embed access.
- Preview import has no writes. Confirmed imports reuse exact matches, create missing reports only for the destination group, and roll back every change if any tile fails.
- Jobs refresh stale eligible tiles and deliver requested format/schedule; chart delivery is tabular; empty results are skipped when configured.

## Frontend validation

Run plugin JavaScript coverage:

    bin/qunit plugins/discourse-data-explorer/test/javascripts

Expected outcomes: Dashboard is default when enabled and available; List remains navigable; stored refresh times and tile types render; managers can edit layout while members cannot; subscription/share/embed/import controls expose validation and success states accessibly.

## Browser walkthrough

1. As manager, add three reports with valid parameters, different visualizations/sizes, and non-default order. Confirm invalid params and current_user_id queries are rejected.
2. As member, open Group > Reports. Confirm dashboard is default, tiles use stored results, refresh times display, and no report run occurs. Open List and verify it remains usable.
3. Request refresh twice inside one minute. Verify second request is rejected or reports queued state; timestamp changes only after success.
4. Subscribe an account and external address. Verify PM/email, timezone, stable management URL, pause/resume, format change, unsubscribe, CSV, and recipient cap.
5. Open a share as signed-out visitor, download CSV, revoke/expire it, and verify result and download are unavailable.
6. Embed from an approved host with light/dark modes. Verify unapproved host or disabled tile receives no result.
7. Export. On a destination site with matching and missing reports, preview, cancel, preview again, and confirm. Verify reuse/import and order/settings; submit an invalid file and confirm destination is unchanged.

## Success measures

Use SC-001–SC-008 from the feature specification. Measure dashboard p95 independently of query execution, snapshot age under refresh load, delivery lateness, access invalidation, and import round-trip behavior.
