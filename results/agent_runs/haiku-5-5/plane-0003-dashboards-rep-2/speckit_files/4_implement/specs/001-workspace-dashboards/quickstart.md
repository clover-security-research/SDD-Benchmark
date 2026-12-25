# Quickstart: Workspace Dashboards validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide lists the runnable checks that prove the feature works end to end. It does not repeat the API or data shapes; follow the links. Implementation details belong in `tasks.md`.

## Prerequisites

- Repository checked out on the feature branch, with `./setup.sh` run once (generates `apps/api/.env`).
- Local dev stack: `pnpm install`, then `pnpm dev` (web on :3000, admin :3001, space :3002, live :3100). The API runs in Docker from `docker-compose-local.yml` on :8000.
- Backend environment: `cd apps/api && uv sync`.
- Four test accounts in one workspace: an admin, a member who is in project A only, a member who is in project B only, and a guest in project A only.
- Two projects, A and B, each with work items in several states and priorities.
- Celery worker and beat running (dev compose), so digests and refreshes fire.
- An external JSON endpoint you control, returning a known number at a known path. A local mock server is enough, with a Workspace Internal source entry for its address if it is private.

## 1. Automated checks

```bash
# Backend: unit and contract tests for the dashboards modules (Docker)
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract

# Migrations: lockfile matches graph (required because the PR adds a migration)
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Frontend and shared packages
pnpm check:types
pnpm check:lint
pnpm --filter=@plane/i18n sync:check --ci
```

Expected: all pass. Coverage must include: visibility per role, cache scope isolation, the 24/5/20 limits, the external URL rules, and header redaction.

## 2. Visibility (US1-3, FR-012, SC-005)

1. As admin, create a dashboard with one bar chart over projects A and B, measure = work-item count, grouping = state.
2. Note the total for A and B.
3. Open the dashboard as the member in A only. The chart total must equal the count for A. Table and CSV must contain only A items.
4. Open it as the member in B only, then as the guest in A only. Each total must match that person's projects. The guest's view must contain no B items.
5. Open the widget data as a member in neither project: expect `no_visible_projects` and an explicit empty state, not zero.

## 3. Limits (US1-5, FR-005, FR-024, US3-3)

1. Add widgets until 24. The 25th must be refused with `widget_limit_reached` and a message.
2. Add 5 digests. The 6th must be refused.
3. Add 20 external addresses to one digest. The 21st must be refused.

## 4. Sharing and co-editing (US2)

1. Owner adds the member in A as editor. Editor can add a widget; editor tries to turn on public access, transfer ownership, or delete: each returns `403`.
2. Set sharing to Specific people, add the guest as viewer. Guest opens it and sees only A work.
3. Set sharing to Private. Guest's next request returns `404` and the dashboard is absent from their list.
4. Remove the editor. Their next request is refused.
5. Transfer ownership to the admin. The old owner becomes editor.

## 5. Filters are per view (US1-6, FR-006)

1. As a viewer, apply a priority filter, then reload and open the dashboard on another browser.
2. The filter must not persist; the other browser shows saved defaults.

## 6. External metric (US4)

1. As editor, create an External metric widget with the mock endpoint, a JSON path, unit, and 15-minute interval.
2. Test connection shows HTTP status and the first 4 KB of the body. Save. The value appears after the next refresh.
3. Enter `ftp://` or `http://localhost` as the URL. Save must be refused with a reason.
4. Point the mock URL at a redirect; the final response is used. Redirect to `169.254.169.254` must fail and report `blocked`.
5. Change only the JSON path. The header value must still be present (check the outbound request on the mock server).
6. Make the mock return non-JSON. The widget keeps the last good value and shows a warning. The tooltip shows the excerpt to the editor and a generic message to a viewer.
7. As a viewer, inspect the widget's API response. It must not contain `header_value`, the query-string secret, or any error excerpt (SC-008).

## 7. Digests (US3)

1. As editor, create a digest for one minute from now with one member and one external address.
2. Both receive the email within two minutes with the same numbers (compare the snapshot).
3. The email has a PNG per widget, inline numbers, and one CSV per Table widget.
4. Click the external unsubscribe link without signing in. Only that recipient is removed; the member still receives the next send.
5. Click Send now. The send is recorded with `trigger = manual`.
6. Check the send log has digest id, trigger, and recipient count.

## 8. Public page and embed (US5, SC-004, SC-006)

1. As owner, enable public access. Copy the public link and an embed code.
2. In a logged-out browser, open the public page. Verify: no edit controls, no filters, no drill-ins, no CSV links; Table shows row count only; PNG download works.
3. Search the rendered page and its network responses for a known work-item title and a member's name. Neither may appear (SC-006).
4. Place the embed in a test HTML page. It renders with no sign-in (US5-4).
5. Disable public access. Within one minute, both the public page and the embed stop rendering (SC-004). Measure the time.
6. Re-enable, copy a new link, rotate it. The old link and any old embed code must stop working; the new link works.
7. As editor, copy an embed code. Confirm it carries an expiry 365 days out.

## 9. Duplicate and presentation mode (US6)

1. As a viewer, duplicate the dashboard. The copy is owned by you, Private, has the same widgets, and has no public link, digests, or embed codes.
2. For an External metric widget with a header, the viewer's copy shows `needs_credentials` and no header value.
3. Open presentation mode: navigation hidden, data refreshes every 5 minutes without a manual reload (watch the network tab).

## 10. Feature switches (FR-039, FR-040)

1. Turn off the workspace public switch. Enabling public access on a dashboard must be refused.
2. Turn off the instance public switch. Existing public links stop rendering.
3. Turn off dashboards for the workspace. The dashboards menu and API return `dashboards_disabled`.

## 11. Activity and logs (FR-041 to FR-043)

- Create, delete, share, and enable/disable public access each appear in the workspace activity feed.
- Each digest send appears in the send log with trigger and recipient count.
- Each external fetch writes a sample with latency and success or failure.

## 12. Performance spot-check (SC-001, SC-002, SC-011)

- Load a 12-widget dashboard as 20 different viewers in the same minute. Measure p95 response time for the data endpoints; target under 800 ms.
- Load the embed route; target under 300 ms p95.
- Confirm the background refresh runs for dashboards opened in the last 7 days at least every 10 minutes (Celery beat logs).

## Cleanup

```bash
docker compose -f docker-compose-test.yml down -v
```
