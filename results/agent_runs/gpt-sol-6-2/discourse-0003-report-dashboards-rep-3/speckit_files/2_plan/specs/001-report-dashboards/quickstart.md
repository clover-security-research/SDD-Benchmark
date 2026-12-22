# Validation quickstart — Report dashboards

Run after implementation, from the Discourse repository root. Use a local Discourse development installation with PostgreSQL, Redis, the repository's Ruby and Node versions, a working mail catcher, and two approved test site origins for transfer and iframe testing.

```sh
bundle install
pnpm install
bin/rake db:migrate
RAILS_ENV=test bin/rake db:create db:migrate
bin/dev
```

Enable `data_explorer_enabled` and `data_explorer_dashboards_enabled` in Site Settings. Create an admin, group owner, delegated manager, member and outsider. Set up two groups, one report shared with the test group and one shared only with the other group. Include a required parameter, a protected-record reference and simple scalar/chart reports. Use synthetic data and approve a public-safe report definition for external surfaces. Run Sidekiq for manual checks.

## End-to-end checks

| Scenario | Run and verify |
| --- | --- |
| Dashboard and roles | Delegate management as owner. Create table, number, bar and line tiles, reorder and resize them, and try invalid parameters and an unshared report. Confirm pending, ready and stale states, Dashboard default, List deep links, and current member/admin access. Confirm outsider denial and access to the existing manual report flow. |
| Refresh and revocation | Request Refresh now twice within a minute. Only one attempt is admitted. With more than 200 due tiles, verify oldest-first progress through subsequent scheduled scans. During a refresh change the parameters or report definition and verify the old attempt cannot publish. Revoke group share, member access and last editor authority independently and verify the next affected view, CSV and queued delivery is blocked. Reauthorize the tile and refresh it. |
| Delivery | Schedule personal weekday and team monthly subscriptions, with an external address, at the next test slot. Check due selection in the chosen timezone, held delivery for old snapshots, stale fallback and skip-empty. Verify PM and email contents/attachments and 100-row table limits. Exercise recipient GET from a mail-link wrapper, pause/resume, format/time changes, add-colleague, duplicate/cap rejection and unsubscribe. Confirm other recipients are unaffected, unsubscribe invalidates the link, and current membership and creator authority govern pending work. Exercise spring gaps and fall overlaps with a frozen clock in job specs. |
| Public share | Create a link, use it signed out and compare the page and CSV for an unauthorized record. Rename, move and resize the tile and verify the link persists. Verify report edits hide old data until a new eligible refresh. Check expiry, revocation, tile removal and creator authority loss. Count only successful page views. |
| Embedding | With sharing enabled and a test HTTPS parent approved in Embedding settings, load the snippet in light and dark. Use a referrer policy that carries the required host/path. Compare with an unapproved parent, a direct browser request, and requests after host removal and embed disablement. Those views receive no result. Verify member navigation in a browser session that supplies membership context. |
| Portability | Export as manager and admin. Inspect v1 contents against the [contract](contracts/interfaces.md). Preview as manager on a second site with matching shared reports, then confirm replacement and refresh. Try missing, ambiguous and unshared reports, invalid parameters and a stale preview. Verify no partial replacement. As admin test creation and sharing from full definitions, and rollback on import failure. Confirm old tile grants end and eligible dashboard-wide subscriptions survive. |
| Audit and feature gate | Verify actor and operation in Group > Manage > Logs, plus email log entries and system PMs. Switch the flag off while jobs are queued and verify dashboard endpoints and new delivery are suspended. Confirm ordinary runs and recurring-report automations still work. |
| Performance and adoption | On design-partner infrastructure populate 12 refreshed tiles and measure p95 from opening Dashboard to all tiles rendered across repeated authorized opens. Target at most 400 ms with zero SQL report executions. Validate distinct weekly viewers and tile views. Compare equal four-week windows for covered manual runs and admin hours, targeting 50% and 80% reductions respectively. |

## Automated validation

```sh
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec
bin/qunit --standalone plugins/discourse-data-explorer/test/javascripts
```

Job tests should drive the scheduled and regular workers with frozen time, including overlapping scans, retries, recipient changes and revocation after claim. Request specs should assert that protected values are absent across HTML, JSON, CSV and delivery, including derived scalar outputs without suitable approval. See the [data model](data-model.md) for lifecycle expectations.
