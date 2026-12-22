# Quickstart: validating Report Dashboards

**Feature**: `001-report-dashboards` | [plan.md](./plan.md) | [data-model.md](./data-model.md) | [contracts/](./contracts/)

This guide shows how to prove the feature works end to end. It covers what to run, what to look for, and the result to expect. Endpoint shapes are in [contracts/http-api.md](./contracts/http-api.md) and [contracts/public-pages.md](./contracts/public-pages.md). They are not repeated here.

## Prerequisites

- A Discourse development environment (`bin/rails`, `bin/rspec`, `bin/qunit`, `pnpm`).
- The Data Explorer plugin is bundled under `plugins/discourse-data-explorer`.
- Run the migrations:
  ```bash
  bin/rake db:migrate
  LOAD_PLUGINS=1 RAILS_ENV=test bin/rake db:migrate
  ```
- Sidekiq is running for the background refresh and delivery checks (`bin/sidekiq`), or jobs run inline in specs.

## 1. Automated checks (primary validation)

```bash
# Server: models, services, jobs, requests, security matrix
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/models/dashboard*
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/services/dashboards
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/lib/delivery_schedule_spec.rb
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/jobs
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/requests/dashboards
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/integration/dashboard_access_removal_spec.rb

# Core plugin API added for activity log entries
bin/rspec spec/models/group_history_spec.rb spec/serializers/basic_group_history_serializer_spec.rb

# Browser flows
LOAD_PLUGINS=1 bin/rspec plugins/discourse-data-explorer/spec/system/dashboard*

# Frontend
bin/qunit plugins/discourse-data-explorer/test/javascripts --filter "dashboard"

# Lint once at the end
bin/lint --fix --recent
```

**Expected**: everything passes. In particular:

| Check | Proves |
|---|---|
| The dashboard request spec asserts `DataExplorer.run_query` is never called and the SQL query count is constant for 1 vs 12 tiles | FR-014, SC-001 |
| The access-removal matrix covers every removal path (un-share, hide, delete, member leaves, manager unmarked, owner demoted, setting off) × every surface (dashboard, delivery, share link, embed, CSV). Every combination returns no data with no job run in between. | FR-019 to FR-022, SC-007 |
| Token tampering: flipping one character of a share, embed or manage token gives 404, and the 21st miss in a minute gives 429 | SC-008 |
| Non-admin import, preview, confirm and tile save never change the `data_explorer_queries` or `data_explorer_query_groups` row counts | SC-009, FR-043 |
| `DeliverySchedule` specs: Europe/Madrid 2027-03-28 02:30 is delivered at 03:00, 2027-10-31 02:30 is delivered once, weekdays skip Saturday and Sunday, and monthly accepts only days 1 to 28 | DST edge cases |
| Refresh enqueuer spec: 250 stale tiles gives 67 enqueued per run, oldest first | FR-015 |

## 2. Manual end-to-end walkthrough

Setup, with dev data:

- In the admin site settings, enable `data_explorer_enabled` and `data_explorer_dashboards_enabled`.
- Create the group `support` with an owner (`maya`) and a member (`tomas`).
- In admin Data Explorer, share two reports with `support`:
  - one with `-- [params]` / `-- int :days = 7`
  - one with a `user_id` column
- Create a third report with a `current_user_id` parameter and share it too.

### Story 1: build a dashboard

1. As `maya`, open `/g/support/reports`. **Expect** the Dashboard view by default, with a List tab beside it.
2. **Add tile**, choose the `days` report, enter `days = abc`, and save. **Expect** an inline error on `days`. Clear the field and save. **Expect** a "missing parameter" error. Enter `14`, choose Bar chart and size 2×1, and save. **Expect** the tile to appear, followed shortly by the result and "Refreshed less than a minute ago".
3. In the picker, **expect** the `current_user_id` report to be shown as unavailable with an explanation.
4. Press **Refresh now** twice. **Expect** the second press to be refused with "can be refreshed again in under a minute".
5. As `tomas`, open the page. **Expect** every tile with no manager controls. Network tab: **expect** only `GET dashboard.json` and no `run` request.
6. As a non-member, request `/g/support/reports/dashboard.json`. **Expect** 404.

### Stories 2 and 3: subscriptions

1. As `tomas`, subscribe to the tile with **Every weekday 08:30 Europe/Madrid**, **Table + CSV**. **Expect** the next delivery to be shown in Madrid time.
2. Run the delivery in the Rails console:
   ```ruby
   DiscourseDataExplorer::SubscriptionRecipient.update_all(next_run_at: 1.minute.ago)
   Jobs::DataExplorer::EnqueueDashboardDeliveries.new.execute({})
   ```
   With Sidekiq running, **expect** a PM from `system` to `tomas` with the table, a CSV and a **Manage this subscription** link.
3. As `maya`, create a team subscription with two email addresses. Trigger it again the same way. **Expect** two entries in `/admin/email/sent` with `List-Unsubscribe` headers, which you can check in MailHog or letter_opener.
4. Open a manage link in a private window. **Expect** the title, schedule and your own settings, with no other recipients. Reload several times and **expect** nothing to change. Pause, then resume, then **Add a colleague** until the limit is reached. **Expect** a limit message.
5. Change one character in the token. **Expect** "This link is no longer available".

### Story 4: share link

As `maya`, open the tile's **Sharing** panel and create a link with the default 90 days. Open it signed out. **Expect** the title, result, refresh age and **Download CSV**, and nothing about the group or SQL. The response should carry `X-Robots-Tag: noindex`, and the view count should go up by one. Revoke the link and reload. **Expect** "no longer available".

### Story 5: embed

1. With no embedding host configured, open the Sharing panel. **Expect** **Allow embedding** to be unavailable with an explanation.
2. Add `localhost:8000` under Admin → Customize → Embedding. Enable embedding and confirm the notice. Copy the snippet into a static page served at `http://localhost:8000`. **Expect** the tile to render, and `?scheme=dark` to switch to dark.
3. Serve the same page from another host or port that is not allowed. **Expect** the browser to refuse the frame. A `curl` request without a matching `Referer` should get 403.
4. Turn embedding off and reload. **Expect** no data.

### Story 6: export and import

Export from the `support` dashboard. In a second dev database, or after renaming the report, import into a group dashboard as a non-admin manager. **Expect** a preview listing per tile "attaches to existing report" or "needs admin review". Confirm the import. **Expect** pending tiles showing no data, and a review item in `/review` for admins showing the name, description and SQL. Approving it makes the tile live. Repeat the import as an admin and **expect** the reports to be created with the `imported-dashboard` tag.

### Story 7: report managers and access removal

As `maya` (the owner), mark `tomas` as report manager. **Expect** an entry in `/g/support/manage/logs`. As `tomas`, create a share link and enable embedding. Remove `tomas` from the group. **Expect** the share link and embed to stop working immediately, with no job run. Tiles he last saved should show "Needs a report manager to re-save" to `maya`.

### Feature switch

Turn `data_explorer_dashboards_enabled` off. **Expect** the Dashboard tab to be gone, and share, embed and manage pages to return 404, with no deliveries on the next tick. Turn it back on. **Expect** everything to resume with the stored data intact.
