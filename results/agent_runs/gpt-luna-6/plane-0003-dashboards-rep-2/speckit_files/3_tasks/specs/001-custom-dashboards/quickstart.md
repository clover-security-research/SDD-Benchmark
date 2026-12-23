# Quickstart: Custom Workspace Dashboards

This guide describes end-to-end validation scenarios for the implementation. It does not create or run tests. See [dashboard-api.md](contracts/dashboard-api.md) for request/response boundaries and [data-model.md](data-model.md) for persisted entities and limits.

## Prerequisites

- Repository dependencies installed with `pnpm install`.
- API environment configured with `./setup.sh`; from `apps/api`, install Python dependencies with `uv sync`.
- Local application services available as described in the repository's `docker-compose-local.yml` setup (API on port 8000, PostgreSQL and Redis) and the web app on port 3000.
- A workspace with an owner/admin, a regular member, and a guest with access to only one of two test projects. Create several work items in both projects with differing states, priorities, labels, assignees, cycles, modules, created dates, and completion dates.
- For external metric scenarios, use a controlled JSON endpoint that can return a number, redirect, delay, oversized body, or error status. Do not use production credentials.

Start the stack with `pnpm dev` after the API/container prerequisites are ready. Open the web app at `http://localhost:3000` and select the test workspace.

## Validate dashboard creation, layout, filters, and project scope

1. Create a private dashboard with a name, description, and icon. Confirm its creator is shown as owner and it is not visible to another workspace member.
2. Add a Number, Bar, Line, Pie/Donut, and Table widget. Configure measures/groupings and filters, and arrange/resize widgets across the 12-column grid. Confirm adding widget 25 is rejected while existing widgets can still be edited and removed.
3. Share with a member and a project-limited guest. Open the dashboard as each account. Confirm the member sees their permitted configured projects and the guest sees only the intersection with their project membership. Remove the guest's project access and refresh; the next request should return no data for that project without disclosing its name.
4. Change date, priority, label, and assignee filters as the guest. Reload and confirm the guest's personal filters persist while the owner's saved dashboard defaults and another viewer's filters remain unchanged.
5. Confirm the table never displays more than 50 rows and uses only configured columns. Download a widget image. Export a signed-in Plane-data widget and verify columns include ID, title, state, assignee, and due date. Drill into a chart series and confirm the resulting work-item list applies the same viewer permission scope.
6. Open presentation mode, confirm controls are hidden and the dashboard fills the viewport, then observe refresh requests at five-minute intervals. Leave the dashboard active and verify the saved-default background refresh completes within ten minutes without requiring a new viewer request.

## Validate collaboration and audit history

1. Add an eligible member as editor. Confirm they can manage widget configuration and digests but cannot transfer ownership or change public access state.
2. Duplicate the dashboard as a viewer. Confirm the new dashboard is owned by that viewer, preserves widget settings (including external metric settings), and can be edited independently.
3. Transfer ownership as owner/admin, then check that the new owner can access the dashboard and that the prior owner follows their remaining viewer/editor grant.
4. Review workspace activity/audit history after create, delete, share changes, public access changes, ownership transfer, and digest send. Confirm records identify the action/dashboard and contain no bearer tokens or external headers.

## Validate external metric source handling

1. Enable external metrics and configure a JSON endpoint with a request header, numeric JSON path, unit, sparkline, and 5/15/60-minute interval. Test the endpoint and confirm the editor sees its HTTP status and no more than 4 KB of response excerpt.
2. Edit the URL and JSON path without sending a new header. Confirm the stored request header remains active but the value is never returned to viewers or included in public/digest payloads.
3. Test an HTTP/HTTPS endpoint returning a number and confirm the value/history update. Then simulate timeout, invalid JSON/path, an error response, >1 MB body, localhost target, and a redirect to a disallowed destination. Confirm each is rejected with an editor-facing error; after a prior success, the last good value remains visible with a stale warning.
4. For a self-managed workspace, configure an approved host/CIDR and confirm only the approved destination can be reached, with redirect validation and the same byte/time limits. Disable external metrics at instance level and confirm source addition and source testing are unavailable.

## Validate digest schedules and independent unsubscribe

1. Configure daily, selected-weekday, and monthly digests with timezone, subject, workspace recipients, and external recipients. Verify invalid schedules, no recipients, more than 20 external addresses, and a sixth digest are rejected.
2. Use “Send now”. Confirm each recipient gets the same owner-scoped snapshot regardless of their Plane project access, with a light-theme image for every widget, inline numbers, and one CSV attachment per Table widget.
3. Unsubscribe one recipient using their link. Send again and confirm only that recipient stops receiving mail. Confirm workspace recipients are sent separately and email headers/tokens do not reveal other recipients.
4. For scheduled delivery, compare the recorded send time with the configured time and confirm at least 95% of deliveries complete within two minutes.

## Validate public links and embeds

1. Enable public dashboards as owner/admin in a workspace where both instance and workspace switches allow it. Open the public page and embed without signing in.
2. Inspect the API response and rendered page. Confirm charts/totals are read-only; no work-item rows, titles, comments, contact details, filter controls, export controls, or drill-in actions appear. A public Table widget shows only a row count.
3. Issue an embed and confirm its expiry is 365 days after issue. Rotate the public link and verify the previous link fails on its next request while the replacement works. Disable public access and verify both page and embed fail on their next request.
4. Disable public dashboards in workspace settings and then instance settings; confirm neither owner nor admin can re-enable public access while the effective setting is disabled.
5. Measure warmed embed response latency under the expected deployment configuration against the 300 ms p95 target; verify dashboard result refresh and access checks still meet their freshness/privacy requirements.

## Automated validation commands

Run these after implementation and test setup. Backend tests use the isolated stack documented in `apps/api/tests/RUNNING_TESTS.md`:

```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest
pnpm --filter web check:types
pnpm --filter web check:lint
```

The scenarios above should be represented by API contract tests for authorization, project intersection, public payload redaction, token revocation, external URL safety, digest scheduling/unsubscribe, and migration/model validation, plus frontend checks for layout, personal filters, presentation mode, and editor/viewer affordances.
