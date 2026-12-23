# Quickstart: Report Dashboards

This is the implementation-phase validation guide. It describes runnable checks for the completed feature; it does not add tests or run them during planning.

## Prerequisites

- A Discourse development environment with the Data Explorer plugin available.
- An administrator account, two groups, a report shared with each group, and users representing a group owner, manager, member, non-member, and administrator.
- The dashboard feature enabled in site settings and at least one valid report with declared parameters.
- For embed scenarios, an `EmbeddableHost` configured for an intranet host. For email-only delivery scenarios, a working test email configuration.

## Validate dashboard creation and rendering

1. Enable the dashboard setting and set the max tile count to 2.
2. As a group owner, open Group > Reports. Confirm Dashboard is the default and List remains available.
3. Add two reports, including one available through a different group. Save valid parameters and select supported visualization/size values.
4. Open the dashboard as an ordinary group member. Confirm both tiles show the last successful results and timestamps, report-related entities render as recognizable links/cards, and saved parameters are not editable.
5. Inspect application/job activity or the request specs to confirm dashboard GET did not execute SQL. Request a manager refresh and confirm it queues; another request in the next minute is rejected/throttled.
6. Attempt a third tile, an invalid typed parameter, and a value outside a declared allowed list. Confirm each write is rejected with a field-specific error.

See [the API contract](contracts/data-explorer-dashboards.md) and [the data model](data-model.md) for response and persistence details.

## Validate manager and report access

1. Grant manager access as a group owner; confirm that user can add/edit/reorder tiles and a normal member cannot.
2. Remove manager access and confirm management is denied immediately.
3. Remove the user's group membership and then remove a report's share with the dashboard group in separate runs. Confirm dashboard, share, embed, and future delivery requests no longer return that report's data.
4. Confirm a tile using a report accessible through another group works only while the actor and dashboard maintain the specified access.

## Validate subscriptions and conversion

1. Create a self-subscription for one tile and a manager-created dashboard subscription for account and email-only recipients.
2. Exercise daily, weekday, weekly, and monthly schedules with explicit timezones. Confirm dashboard delivery uses tile order; chart results become tables; CSV appears only when selected; and skip-empty suppresses empty results.
3. Follow one recipient's same manage link across separate deliveries. Change only that recipient's format/time, pause/resume, unsubscribe, and add an email-only colleague. Confirm the other recipients are unaffected and the configured external limit is enforced.
4. Remove an account recipient from the group and confirm their next delivery is suppressed.
5. Open an existing recurring Data Explorer automation management page and convert it to a group subscription. Confirm the existing automation remains enabled and functional.

## Validate public share and embed

1. Create links with 7, 30, 90-day, and no-expiry settings. Open each while signed out and download CSV.
2. Revoke one link and expire another; confirm both the page and CSV endpoint stop returning report data.
3. Enable embedding for a tile. Load it from an approved host in light and dark mode; confirm a signed-in member sees Open in Discourse.
4. Request the same embed from an unapproved host, disable embedding, and remove the report's group share. Each request must withhold the tile content.

## Validate export/import

1. Export a dashboard and confirm the file contains version 1 layout, tile settings, saved parameters, and report definitions, but no cached results, recipient data, or capability tokens.
2. Import into a site with one exact name+SQL match and one missing report. Preview the replacement, confirm it, and verify exact-match reuse and destination-group availability of the imported definition without manager SQL edit permission.
3. Import a file with one invalid tile/parameter and confirm the current dashboard and report shares are unchanged; verify the error identifies the failing tile.

## Implementation-phase commands

Run targeted server and browser tests for the new plugin models/services/controllers and group reports UI, followed by the repository's normal lint command for changed files. Expected test paths belong under `plugins/discourse-data-explorer/spec` and `plugins/discourse-data-explorer/test/javascripts`; exact commands should use the current repository `bin/rspec`, `bin/qunit`, and `bin/lint` helpers.
