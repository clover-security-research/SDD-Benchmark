# Quickstart: Custom Workspace Dashboards

Use this guide after the feature is implemented to validate the primary flows end to end. The API and browser must point at the same local workspace and database.

## Prerequisites

- Node.js and pnpm versions used by this checkout.
- Docker and Docker Compose.
- A local Plane instance initialized with `./setup.sh` and test users in one workspace.
- One workspace owner/admin, one editor, two viewers with different project memberships, and one guest.
- Email delivery configured to a local/test SMTP sink for digest checks.
- For external-metric checks, an HTTP JSON test endpoint; internal targets must be explicitly allowed in workspace settings.

Start the application and local API using the repository instructions:

```bash
pnpm dev
```

`pnpm dev` starts the web app and other frontend services; run the local API with the repository's Docker setup on port 8000. Use the web app on port 3000.

## Validate a dashboard build and layout

1. Sign in as a workspace member and create a dashboard with a name, description, and icon.
2. Add a number widget, a grouped bar or line widget, and a table widget. Configure projects, measures, groupings, filters, and table columns.
3. Move and resize widgets; reload the page and verify the 12-column arrangement and settings persist.
4. Add widgets until 24 are present and try to add one more.

**Expected**: Dashboard owner is the creator; all widget settings and positions survive reload; the 25th widget is rejected without changing the existing 24.

## Validate sharing and project isolation

1. Make a dashboard private, then selected-member, then workspace-visible. Include a guest as a viewer and confirm the workspace audience includes guests.
2. Add an admin/member as editor. Try widget and digest changes as editor and viewer.
3. Configure a widget with projects visible to the owner but only one of the two viewers. Open it as each viewer, then revoke one viewer's project membership and reload.
4. Change dashboard-level filters in one browser session and open the dashboard in another viewer session. Duplicate the dashboard as a viewer.

**Expected**: Viewer/editor permissions match the role; every query excludes projects inaccessible to its current viewer; viewer filters do not alter saved defaults or other viewers; duplicate is separately owned and retains widget configuration.

## Validate exports, drill-in, and presentation

1. On an in-app widget, use view-as-table, download PNG, and download CSV. Confirm CSV columns include work-item ID, title, state, assignee, and due date.
2. Select a bar or pie/donut slice and inspect the resulting in-app work-item list.
3. Open presentation mode and wait for the five-minute refresh interval or verify its configured timer.

**Expected**: In-app exports and drill-in reflect the widget's active filters and accessible projects; presentation hides app navigation and refreshes every five minutes.

## Validate external metrics

1. Configure an HTTPS JSON source with a request header, value path, unit, sparkline setting, and 5-, 15-, or 60-minute interval. Test the source and adjust the path.
2. Test an HTTP redirect to an approved host, a redirect to an unapproved internal host, an unsupported URL scheme, a timeout, a large response, and an invalid value path.
3. After a successful fetch, make the source fail and reopen the dashboard.

**Expected**: Test displays HTTP status and at most 4 KiB of body; every redirect is revalidated; unsupported schemes and unapproved internal addresses are rejected; last good value remains with the latest bounded warning after failure; configured header remains editable but is never returned in plaintext to unauthorized clients.

## Validate digest schedules and unsubscribe

1. Create daily, weekly, and monthly digests using different timezones, including a schedule near a daylight-saving transition. Add workspace members and external addresses, staying within configured limits.
2. Use Send now and confirm the local SMTP sink receives one email per subscribed recipient.
3. Advance a scheduled digest to due time in the test environment and exercise retry/duplicate delivery.
4. Unsubscribe one recipient and resend.

**Expected**: Each widget has a PNG, number widgets have inline values, and tables have CSV attachments; all recipients receive the same owner-scoped snapshot; sends complete within two minutes of the due time under the success-criteria load; retry does not create a duplicate send; unsubscribing one recipient does not affect others; activity records include trigger and recipient count.

## Validate public and embed access

1. Enable public dashboards in instance and workspace settings, publish a dashboard, and open the public link and embed in a private browser window.
2. Inspect the full network payload and rendered table widgets for issue rows, titles, comments, or contact data.
3. Rotate the public link, disable public access, and test previously issued public/embed URLs. Test embed expiry at the 365-day boundary using a controlled clock.

**Expected**: Anonymous views render aggregate charts/totals only; public responses do not offer issue exports; rotation, disablement, feature-flag changes, and expiry make previous access unavailable on the next request; corresponding workspace activity events are present.

## Automated checks

Run checks from the repository root after feature-specific tests have been added:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
pnpm check:types
pnpm check:lint
pnpm --filter=@plane/i18n sync:check
```

For broader API verification, use the full Docker pytest suite in `apps/api/tests/RUNNING_TESTS.md`. Confirm generated migrations and `apps/api/migrations_lockfile.txt` are committed together. See [data-model.md](data-model.md) for persistence/validation details and [contracts/dashboard-api.yaml](contracts/dashboard-api.yaml) for request/response boundaries.
