# Validation after implementation

Use a disposable Discourse development site with repository Ruby and pnpm dependencies installed, PostgreSQL, Redis, background workers and captured outbound mail. Run from the repository root.

```bash
bin/rake db:migrate
RAILS_ENV=test bin/rake db:migrate
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/ember-cli
```

Run workers with `bundle exec sidekiq` if absent. Use frozen time in job specs and separate database connections for concurrent writes. See [interfaces](contracts/interfaces.md) and [state rules](data-model.md).

1. Enable Data Explorer alone. Verify group List, manual runs and recurring PMs. Create Support with owner, delegate, member and former member plus Leads with one restricted report. Enable dashboards and grant Support its first report. Expect empty Dashboard and working List. Delegate a member and verify only owner/admin can change delegation.
2. Save a 14-day bar chart, median Number and unanswered Table. Test Line, keyboard and drag moves, sizes and reload as member. Check read-only values, filtered cards, pending, success, empty and forced failure states. Reject unknown, mistyped and disallowed parameters, tile 25 and unauthorized Leads selection. Edit SQL and finish an older worker late. Expect no obsolete data.
3. Seed 201 stale tiles across groups. Tick 15 minutes twice and check 200 maximum per cycle and deferred work. Race two managers within 60 seconds. Expect one manual request. Measure 12-tile opens with browser timings and execution instrumentation, including cold opens. Require partner p95 below 400 ms and zero report executions on opens.
4. Schedule weekday 08:30 Europe/Madrid Table + CSV across Friday to Monday and monthly first-day packs to five outside addresses. Advance five-minute ticks for a week including duplicate jobs. Exercise weekly, daily, DST gaps and overlaps. Check one copy per eligible occurrence, subject, ordered ages, 100 of 101 rows and full CSV. Verify skip-empty, failed pack withholding, refresh before stale sends, PM history and email logs.
5. Open rewritten personal links from two sends signed out. GET changes nothing. Change format/time, add a colleague, pause, resume and unsubscribe. Check independent controls and dead old links. Race additions at nine addresses, duplicates and account aliases. Expect at most ten unique outsiders and no self-subscription invitations.
6. Publish a link and embed on approved HTTPS page. Test light/dark without cookies, direct navigation, wrong host/path and removed host. Rename and reorder, verify stable link and CSV, then expire and revoke independently. For each channel queue work before withdrawing grants, management, membership or feature access. Verify next affected access and delivery disclose nothing. Restore roles and confirm withdrawn publications stay dead. Re-enable setting and verify retained configuration.
7. Export and inspect allowlisted fields. Preview on another site with one exact grant and one approved missing definition. Cancel, corrupt parameters, revoke approval between preview and confirmation and force a late write failure. Compare database state before and after each failure. Confirm valid replacement twice with fresh previews. Verify reuse, tag, ownership, grants, new tile IDs, terminated tile distributions, retained dashboard schedules and refresh. Check group history and logs for credential absence.
8. Before rollout capture four full weeks of manual runs, weekly distinct report viewers and admin request hours. Use the same report cohort and union of List/detail and dashboard viewers in both periods. Compare total runs divided by summed weekly distinct viewers for four full weeks after adoption at Lumen. Flag zero denominators as insufficient evidence. Require at least 50% reduction and 80% fewer partner admin hours. Report weekly dashboard viewers and tile views separately. Record independent completion and easy or very easy rating from one lead per site across four partners.
