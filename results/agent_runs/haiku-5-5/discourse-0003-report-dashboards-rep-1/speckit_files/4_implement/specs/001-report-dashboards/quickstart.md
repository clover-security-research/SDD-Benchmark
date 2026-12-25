# Quickstart: Report Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A validation guide, not an implementation guide. It shows how to run the feature and check each user story. Data shapes are in [data-model.md](./data-model.md) and [contracts/http-api.md](./contracts/http-api.md).

## Prerequisites

- A local Discourse development environment (the repository's standard setup, with Postgres and Redis running).
- An admin account, plus at least three test users: a group **owner**, a plain **member**, and a second group the owner belongs to.
- Repository root: `/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261224-133326-dfd1bf`.
- Use the repository helpers: `bin/rake`, `bin/rspec`, `bin/qunit`, `bin/lint`. Do not use `bundle exec` directly.

## Setup

```bash
# Apply the plugin's new migrations
bin/rake db:migrate

# Enable the feature (or do it in Admin > Settings)
bin/rails runner 'SiteSetting.data_explorer_enabled = true; SiteSetting.data_explorer_dashboards_enabled = true'
```

Create test data as admin: a group `marketing` with the owner and member, two reports shared with `marketing`, and one report shared only with the owner's second group. Mark the owner as a report manager, or leave them as group owner.

## Scenario 1: Member views the dashboard (US1)

1. Sign in as the member. Open `/g/marketing/reports`.
2. **Expect**: the **Dashboard** tab is selected by default. The **List** tab is still there.
3. Open the dashboard. **Expect**: every tile shows a result and a "Refreshed N min ago" label, or "Not yet refreshed" for tiles with no stored result.
4. Check the server log for `data_explorer` query runs during the page load. **Expect**: none (FR-012, SC-002).

## Scenario 2: Manager builds the dashboard (US2)

1. Sign in as the owner. Open the Dashboard tab and choose **Add tile**.
2. **Expect**: the picker has two sections, "This group's reports" and "Your other reports".
3. Add a tile from the second group's report, set a parameter, choose **Bar chart**, and save.
4. Try saving with a required date parameter empty. **Expect**: the save is refused and the message names the parameter.
5. Click **Refresh now** twice within a minute. **Expect**: the second click is refused (429).
6. Sign in as the member and try the add-tile endpoint directly. **Expect**: 403.

## Scenario 3: Subscriptions (US3)

1. As the member, subscribe to one tile: daily, 08:30, `Europe/Madrid`, Table + CSV, Skip when empty on.
2. Trigger the delivery job for that subscription (`bin/rails runner` with `Jobs::DeliverDashboardSubscription.new.execute(subscription_id: ...)`), or wait for the minute job.
3. **Expect**: a private message from the system user with the table and the CSV attached.
4. As the owner, add an email-only recipient to a monthly dashboard subscription. Add a tenth external address, then an eleventh. **Expect**: the eleventh is refused.
5. Open the manage link from the delivery email without signing in. **Expect**: the manage page, with no sign-in prompt.
6. Pause, then trigger a delivery. **Expect**: nothing is sent to that recipient. Resume, then trigger again. **Expect**: a delivery.

## Scenario 4: Share link (US4)

1. As the owner, create a share link for a tile with a 7-day expiry. Copy the URL.
2. Open it in a private browser window. **Expect**: the tile title, result, "Refreshed N min ago" and a **Download CSV** button.
3. Revoke the link on the Sharing panel. Reload. **Expect**: the neutral not-found page.

## Scenario 5: Intranet embed (US5)

1. Add an intranet host to the embedding settings (Admin > Settings > Embedding, the existing list).
2. As the owner, turn **Allow embedding** on for a tile and copy the snippet.
3. Load a test page on the listed host, signed out. **Expect**: the tile renders.
4. Load the same snippet on an unlisted host. **Expect**: the tile does not render.
5. Open the embed with `scheme=dark`. **Expect**: the dark colours.
6. Turn embedding off and reload. **Expect**: the tile is no longer shown.

## Scenario 6: Export and import (US6)

1. As the owner, choose **Export dashboard**. **Expect**: a file named after the group.
2. On a second site (or after deleting one report), import as the owner. Use **Preview** first.
3. **Expect**: the preview lists each tile and whether its report matches an existing report.
4. Confirm. **Expect**: tiles and layout replaced. A tile whose report exists is attached to it, with no duplicate.
5. Edit the file so one tile's `params` fail a check, and import again. **Expect**: nothing changes and the failing tile is named.
6. Change the export `version` to `2`. **Expect**: the import is refused.

## Automated checks

```bash
# Models, services, jobs, controllers and public pages (plugin specs)
bin/rspec plugins/discourse-data-explorer/spec/models plugins/discourse-data-explorer/spec/services plugins/discourse-data-explorer/spec/jobs plugins/discourse-data-explorer/spec/requests

# Frontend components and routes
bin/qunit plugins/discourse-data-explorer/test/javascript --filter "dashboard"

# System specs for the Dashboard tab and the manage page
bin/rspec plugins/discourse-data-explorer/spec/system/dashboard_spec.rb

# Lint the changed files, once implementation is done
bin/lint --fix --recent
```

## Expected outcome

Every scenario above behaves as described. Automated checks pass. Any deviation from the spec is recorded against the relevant FR, and the open items in [research.md](./research.md) are settled before the beta.
