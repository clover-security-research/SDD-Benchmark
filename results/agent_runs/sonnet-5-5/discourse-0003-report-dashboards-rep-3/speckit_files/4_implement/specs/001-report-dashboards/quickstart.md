# Quickstart: validating Report Dashboards

Prerequisites: a dev site (`bin/rails s` / `bin/ember-cli`), plugin enabled, `bin/rails db:migrate`.
Spec references: [spec.md](./spec.md); data in [data-model.md](./data-model.md); endpoints in
[contracts/](./contracts/).

## 1. Automated checks
```bash
bin/rspec plugins/discourse-data-explorer/spec          # models, services, jobs, requests, system
bin/qunit plugins/discourse-data-explorer/test/javascripts
bin/lint --fix <changed files>
```
Expected: green. The shared example group "every channel honours access withdrawal" covers dashboard,
subscription delivery, share link, embed and CSV for: report unshared, member removed, manager removed,
user suspended/deleted (SC-006, US6).

## 2. Manual scenarios (dev site)
1. **Off by default** — confirm Reports shows only the list; `/g/<group>/reports/dashboard` and the public
   paths return 404. Turn on `data_explorer_dashboards_enabled`.
2. **US1** — as group owner add three tiles; as a member confirm results and "Refreshed N min ago" with no
   query execution (check the Rails log / request spec for zero `run_query`). Try a bad parameter (named
   error), a 25th tile (refused), and Refresh now twice (second 429).
3. **US2** — member subscribes weekdays 08:30 Europe/Madrid; owner adds two email-only recipients (11th
   refused). Run the dispatcher in the console (`Jobs::DispatchDashboardDeliveries.new.execute({})`);
   check PM, email in `/admin/email/sent`, CSV attachment, subject format, identical manage link twice, and
   that the link works signed-out and after being wrapped in a rewriting URL.
4. **US3** — create 7-day link; open signed-out; download CSV; revoke; same visitor sees the generic page.
5. **US4** — add the dev host to Embedding settings; frame the snippet from it (works), from an unlisted host
   and with `Referrer-Policy: no-referrer` (both blocked).
6. **US5** — export, import into a second site as non-admin with a missing report (declined, listed), then as
   admin (report created, tagged `imported-dashboard`).
7. **US6** — unshare a report, remove a member, unmark a manager; confirm all four channels stop within one
   cycle and instantly for dashboard/link/embed reads.
8. **Perf (SC-001)** — seed 12 tiles; the dashboard request spec asserts constant query count; measure p95
   with `bin/rails runner` benchmark or browser network panel (< 400 ms).

## 3. Security checks
Guess/enumerate: sequential embed ids, share secrets, manage secrets (all 404, identical bodies);
non-admin import never persists SQL; no secrets or recipients appear in the export file; XSS payloads in
titles and cells are escaped on every page.

## Verification notes

The implementation environment had no Ruby, Bundler or PostgreSQL, so none of the following were run:
the migrations, `bin/rspec plugins/discourse-data-explorer/spec`, `bin/qunit`, `bin/lint --fix`, and the
manual scenarios 1–8 above. Code and specs were written and cross-checked by reading only. Before merging,
run the automated checks in section 1 and walk through the manual scenarios, then record any deviations here.
