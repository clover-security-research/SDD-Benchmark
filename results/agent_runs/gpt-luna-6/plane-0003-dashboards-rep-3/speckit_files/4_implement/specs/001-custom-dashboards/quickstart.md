# Custom Dashboards Validation Quickstart

This guide validates the feature after implementation. It covers the user flows and access boundaries in [spec.md](spec.md); the API shapes are in [contracts/dashboard-api.md](contracts/dashboard-api.md), and stored entities are in [data-model.md](data-model.md).

## Prerequisites

- A local Plane checkout with dependencies installed (`pnpm install`).
- Local API configuration generated once with `./setup.sh` and Docker available for the API stack.
- A workspace with an admin, a member, a guest, and at least two projects whose memberships differ between two users.
- Email delivery configured for digest checks. For metric checks, use a controlled HTTPS JSON endpoint that returns one numeric field and a controlled redirect endpoint.

## Start Plane

From the repository root:

```bash
pnpm dev
```

This starts the web, admin, space, and live development apps; the API runs in Docker according to the repository's local development setup. Sign in to the web app and open the target workspace.

Open the custom dashboard list at `/{workspaceSlug}/dashboards` (replace `{workspaceSlug}` with the workspace URL slug). The fixed home dashboard remains available through its existing workspace route.

## Validate dashboard creation, collaboration, and layout

1. From the dashboard list, create a dashboard and enter its detail page. Set its name and description, add a number, chart, and table widget, and enter project IDs in the project selector field. Drag cards to reorder them and use the width control to resize them.
2. Add one editor and one viewer, then open the same dashboard in separate sessions. Confirm the editor can change widget settings/layout and the viewer cannot.
3. Add widgets until there are 24. A further add must fail with a clear limit message and the dashboard must still contain 24 widgets.
4. Transfer ownership to another active workspace member. Confirm ownership controls switch to the new owner and the old owner retains only any separately granted role.
5. Attempt the same transfer to a guest or a user outside the workspace; it must be rejected.

## Validate scoped metrics, personal filters, and exports

1. Configure a Plane-data widget with projects A and B. Open the dashboard as a viewer who can access only project A; no result or table row may come from project B.
2. Change priority, label IDs, assignee IDs, and created-date filters as one viewer, then apply them. Confirm their widgets update, saved defaults remain unchanged unless explicitly saved, and a second viewer's results remain unchanged.
3. Open a chart as a table, export a chart image, export chart work items to CSV, and select a chart segment. Confirm the CSV has ID, title, state, assignee, and due date, and the segment opens a filtered in-app list.
4. Configure a table with more than 50 matching records. Confirm only 50 rows are returned/exported.
5. Enter presentation mode. Confirm dashboard chrome is hidden, the view fills the screen, and the data request repeats at five minutes.

## Validate external metric configuration and failure recovery

1. As an owner/editor, configure an HTTPS JSON endpoint, authorization header, numeric JSON path, unit, and a 5-, 15-, or 60-minute refresh. Add the metric widget; the page tests its source after saving and shows the response status/body excerpt.
2. Confirm test output includes HTTP status and no more than the first 4 KB of response body. Confirm an authorized editor can return to edit/test the saved header.
3. Use an allowed redirect endpoint and confirm success. Attempt unsupported schemes, localhost, unapproved private destinations, and redirects to unapproved destinations; each must be rejected.
4. After one successful refresh, make the source fail or return an invalid path. Confirm the last successful value remains visible with a warning containing bounded recent error details.
5. On a self-managed workspace, approve a controlled internal host/range as admin and confirm the approved source succeeds while a different private destination remains blocked.

## Validate digests and unsubscribe

1. Create the weekly digest from the dashboard page with an external email or workspace member ID. The digest API also accepts daily and monthly frequencies, selected weekdays or month day, timezone, delivery time, and up to 20 external addresses. Confirm the fifth active digest is allowed and a sixth is rejected.
2. Use “Send now.” Confirm all recipients receive the same owner-scoped snapshot, widget images/inline values, and one CSV attachment for each table widget.
3. Unsubscribe one recipient and send again. Confirm that recipient is omitted and the other recipient still receives the digest.
4. Schedule a delivery within the next run window and compare the scheduled time with the delivery record; it must be sent within two minutes. Confirm the record shows scheduled/manual origin, digest, and recipient count, and retries do not produce duplicate messages.

## Validate public link and embed privacy

1. Enable public access while instance/workspace switches allow it. Open both the public link and an embed in a signed-out browser.
2. Inspect the API response and browser network responses: confirm chart aggregates are present, table widgets include only row count, and no work-item names/rows, comments, project IDs, or people's contact details are present. Confirm filter changes, drill-in, and work-item CSV are unavailable.
3. Rotate the public link and reload the previous link; it must stop working. Copy a new iframe embed code, verify its 365-day expiry in the API response, and confirm it works while public access is enabled.
4. Disable public access at dashboard, workspace, then instance scope. The next request using every existing public/embed token must return unavailable and contain no dashboard data.

## Validate duplicate and access revocation

1. Duplicate a dashboard as a viewer. Confirm the copy is owned by the viewer, includes widget configuration (including external metric settings), and has independent widget/layout edits.
2. Remove a viewer from the dashboard/workspace or revoke their project access. On their next API request, confirm the dashboard or newly inaccessible project data is no longer returned.

## Performance acceptance

Measure with representative seeded workspace data and the deployment's normal load/metrics tooling. Run authenticated and anonymous scenarios separately, warm the aggregate cache, and capture p95 plus request concurrency:

- Open a 12-widget dashboard with 300 concurrent viewers: p95 under 800 ms (SC-001).
- Load an enabled public embed at p95 under 300 ms (SC-002).
- For a scheduled digest sample, compare due time and send completion; target every delivery within two minutes (SC-003).
- Verify access-control and public-payload checks report no forbidden project or personal/work-item data (SC-004/SC-005).
- In first-use usability validation, ask participants to create a dashboard with a number, chart, and table, arrange the widgets, invite an editor, and choose a sharing setting without coaching; at least 90% must complete the task (SC-006).
