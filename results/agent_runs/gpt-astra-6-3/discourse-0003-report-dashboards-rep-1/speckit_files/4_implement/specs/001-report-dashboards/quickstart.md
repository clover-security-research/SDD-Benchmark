# Dashboard validation guide

Run after implementation on an isolated development site with repository Ruby and pnpm dependencies, PostgreSQL, Redis, a worker and a local mail sink. Use disposable accounts and synthetic reports. Run from repository root.

```bash
bundle install
pnpm install --frozen-lockfile
bin/rails db:migrate
RAILS_ENV=test bin/rails db:migrate
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/ember-cli
```

Start the worker in a separate terminal with `bundle exec sidekiq` if the development launcher does not already run one. Sign in as admin, enable Data Explorer and create Support and Leads, an owner, a delegate, an ordinary member and an outsider. Share three admin-authored queries with Support including a 14-day parameter, numeric data and more than 100 rows. Share one only with Leads. Use [interfaces](contracts/interfaces.md) and [state rules](data-model.md) as expected results.

1. With dashboards off verify List, manual CSV and existing recurring PMs. Enable dashboards and check defaults. Open empty Reports as member and owner. Delegate management, add Number, Bar and Table, reorder and resize, then reopen as member after workers complete. Check identical order and age, no edit controls, no restricted cards, and List access. Reject Leads publication until an admin grants Support access.
2. Use frozen-time job specs to race two refresh requests within a minute, supersede a running job, fail a refresh and process 201 hosted tiles. Expect one accepted manual request, no stale overwrite, failure with unchanged authorized prior age and deferred work in the next interval.
3. Schedule weekdays 08:30 Europe/Madrid with both formats and a monthly first-day pack to five test addresses. Advance through five-minute ticks, weekends, DST gaps and folds and a short February with day 31. Verify one PM or logged email per due recipient, 100 preview rows, complete attachment and ordered titles. Fail one refresh and retry. Check empty versus failed, no duplicate pack, stable rewritten links, safe GET, isolated pause and unsubscribe, and simultaneous additions at the limit.
4. Open a permanent share anonymously, rename and move the tile, download CSV and verify page count. Frame both schemes from allowed and unapproved origins with cookies blocked. Test direct navigation, removed host, expiry and revocation. Verify no data on denied responses.
5. Repeat with queued work while removing a member, demoting a delegate, withdrawing a grant, deleting a query or group and disabling dashboards. Check every read, attachment generation, download and send. Restore rights and verify retired capabilities remain dead. Inspect group history and delivery logs.
6. Export to a second site with an existing layout, one matching grant and one missing report. Cancel preview, then try without approval, invalid parameters, duplicate refs, overlap, excess tiles and a changed file after preview. Compare reports, grants, tiles and links before and after each rejection. Approve the exact missing definition locally and confirm. Verify tag, ownership, fresh results, preserved layout, retired old links and surviving dashboard subscriptions.

## Release evidence

- SC-001 and SC-005–006 — Time at least 100 warm-site navigations from Reports click to last visible result paint for 12 populated tiles. Record environment, p95 under 400 ms and zero runner invocations attributable to opens. Require zero unauthorized successes and complete round-trip and rollback assertions.
- SC-002–004 — Compare Lumen manual runs for the same reports across four weeks before and after, checking corresponding tile impressions and weekly distinct viewers for at least 50% replacement. Compare monthly recurring-request admin hours with the prior month for at least 80% reduction. Record all four partners completing their primary workflows after initial approval without new admin requests and confirming suitability.

## Implementation validation

Run the browser measurement separately with a warm test installation and report its JSON output alongside the host CPU, database version and active theme.

```bash
DASHBOARD_BENCHMARK=1 LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/system/dashboard_performance_spec.rb
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/system/dashboard_lifecycle_spec.rb plugins/discourse-data-explorer/spec/requests/dashboard_imports_spec.rb plugins/discourse-data-explorer/spec/services/import_dashboard_spec.rb
```

Deploy the usage migration before enabling dashboards. For the 28 days preceding activation, sum daily `manual` totals from `data_explorer_usages` by group and query for the reports selected for rollout. Repeat for the next 28 days, including `impression` totals and weekly counts of `viewer` records. Retain the activation date and report cohort with the comparison. Collect recurring-request hours for the preceding and following full month and record each partner's workflow, further administrator interventions and feedback after observation.

The implementation environment lacked native Ruby, PostgreSQL server, Redis and installed project packages. Rails migrations, RSpec, QUnit and repository lint could not start. The 100-navigation p95, compressed response size, query counts, cross-site revocation matrix and transactional round trip remain unmeasured. Independent syntax checks used Ruby 3.4 WebAssembly and Glimmer. Isolated checks exercised version 1 parsing, layout validation and PostgreSQL JSONB preview selection for 0, 1, 19, 20, 21 and 10,000 rows. These checks do not establish the release criteria.
