# Quickstart: Workspace Dashboards

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide runs the feature locally and checks each user story end to end. It does not contain implementation code. Endpoint shapes are in the contracts, and entity rules are in the data model.

---

## 1. Prerequisites

- Docker and Docker Compose.
- Node and pnpm, as set by the repo (`package.json`, `pnpm-workspace.yaml`).
- `uv` at the version in `apps/api/pyproject.toml` (`required-version`).
- Repo setup done once: `./setup.sh` (creates `apps/api/.env`).
- Feature flag: after the migration, set `WorkspaceDashboardSettings.is_enabled = true` for the test workspace (Django admin or `manage.py shell`). The sidebar item "Dashboards" appears only then (FR-047, FR-048).
- Instance switches (env, default on): `ENABLE_PUBLIC_DASHBOARDS=1`, `ENABLE_EXTERNAL_METRIC_WIDGETS=1`.
- For digests and PNGs: the digest renderer container, started with the dev compose file once it exists (`DASHBOARD_RENDERER_URL`, `DASHBOARD_RENDERER_TOKEN`).
- For external metrics: a test HTTP endpoint that needs a token header (for example, a small local server on the Docker network), and `internal_sources` set to include it when testing the private-network case.

## 2. Setup

```bash
# Backend
cd apps/api && uv sync && cd -
docker compose -f docker-compose-local.yml up -d        # API on :8000
pnpm dev                                                # web :3000, space :3002

# Migrations (after models are written)
cd apps/api && uv run python manage.py migrate && cd -

# Frontend dependency (react-grid-layout) comes from the pnpm catalog
pnpm install
```

Seed two projects, `Project A` and `Project B`. Create work items in each, with states, priorities, labels, assignees and estimate points. Create two users: `Member 1` who belongs to both projects, and `Member 2` who belongs to A only. Create one guest `Guest 1` who belongs to A only.

## 3. Validation scenarios

Each scenario maps to a spec user story and a success criterion.

### V1: Create and view a dashboard (US1, FR-001, FR-010 to FR-013)

1. As Member 1, open **Dashboards** and create "Ops board". Expect an empty grid with a hint on adding widgets (US1 scenario 1).
2. Add a bar chart over A and B, measure work-item count, group by state. Expect counts per state summed across A and B (US1 scenario 2).
3. Add a number widget over A and B, and a table widget with columns title, state, assignee, due date. Expect the table to show at most 50 rows (US1 scenario 4).
4. Open the dashboard as Member 2. Expect the bar chart and number to count only A, and a notice that one project is hidden (US1 scenario 3, FR-013). Expect `hidden_project_count = 1` in the data response.
5. Open as Guest 1. Expect the same result as Member 2 (guests see only their projects, FR-013).
6. Create a widget that uses only project B as Member 2. Expect the empty state "none of its projects are visible to you" and not a zero (edge case).

Check: `GET /api/workspaces/{slug}/dashboards/{id}/data/` returns `hidden_project_count` per widget, matching the UI.

### V2: Filters and personal state (US1 scenarios 5 and 6, FR-006)

1. As Member 1 (owner), apply a priority filter and save it as default. Expect every Plane-data widget to update.
2. As Member 2, change the date range to 7 days. Expect only Member 2's view to change.
3. Reload as Member 1. Expect the owner's saved default, not Member 2's change.

### V3: Sharing and permissions (US2, FR-003, FR-004, FR-042 permissions table)

1. As Member 1, set access to "Specific people", add Member 2 as viewer. Member 2 opens it (US2 scenario 2).
2. Add Member 2 as editor via the share endpoint. Member 2 adds a widget. Expect success (US2 scenario 1).
3. Remove Member 2 as editor. Member 2's next request to edit returns `403`, with no re-login needed (US2 scenario 6, FR-043).
4. Set access to "Private". As Guest 1, list dashboards and open the dashboard directly. Expect it to be absent from the list and `404` on open (US2 scenario 4).
5. Set access to "Workspace". Guest 1 can view (US2 scenario 3).
6. As Guest 1, try to create a dashboard. Expect `403` (FR-001).
7. As Member 2 (viewer), choose Duplicate. Expect a copy owned by Member 2, with the same widgets, layout and filter defaults, no digests, and public access off (US2 scenario 5, FR-007).

### V4: Digests (US3, FR-025 to FR-032, SC-004)

1. As Member 1, create a weekly digest for a time two minutes ahead in `Europe/Warsaw`, with one workspace member and one external address (US3 scenario 1). Expect `next_run_at` shown in that time zone.
2. Wait for the scheduled time. Within two minutes, each recipient gets their own email with a PNG per widget and CSV for the table widget (US3 scenario 2, FR-027, FR-028).
3. Confirm the external recipient sees the owner's full view, including values Member 2 cannot see (US3 scenario 3, Assumptions). This is the privacy decision flagged in research §4.
4. Press **Send now**. Expect the email within a minute and an activity entry with trigger `manual` and the recipient count (US3 scenario 4, FR-032). Press it again within 5 minutes: expect `429` (FR-029).
5. Click the unsubscribe link in the external email. Expect a confirmation page with no login. Check the digest no longer sends to that address, and other digests still do (US3 scenario 5, FR-030).
6. Try to add a sixth digest. Expect `400` with `digest_limit` (US3 scenario 6).
7. Try to add 21 external addresses. Expect `400` with `external_recipient_limit` (FR-026).
8. Create a digest on a dashboard with no widgets, and let it come due. Expect no email and the reason shown in digest settings (edge case).

Check: the activity feed shows digest runs with no recipient addresses (Assumptions, activity).

### V5: External metric widgets (US4, FR-016 to FR-024, SC-009)

1. As Member 1, add an external metric widget with a URL, a header name and value, a JSON path `data.uptime`, a unit `%`, and refresh 5 minutes (US4 scenario 1).
2. Press **Test connection**. Expect the HTTP status and up to 4 KB of the response body. Expect the header to still show as saved, masked (FR-017, US4 scenario 2).
3. Set the path to a wrong key. Expect `path_not_found` and the body excerpt to help find the right path (SC-009).
4. Point the URL at a redirect to another allowed address. Expect the redirect followed (US4 scenario 3, FR-018).
5. Try `ftp://...`, `http://localhost:...`, and a private address not in `internal_sources`. Expect each save refused with a reason (US4 scenarios 5 and 6).
6. Add the private address to **Workspace settings → Dashboards → Internal sources**. Expect the fetch to succeed (US4 scenario 6).
7. Make the endpoint fail. Expect the widget to keep the last good value and show a warning badge. The tooltip shows the status and excerpt for owners and editors (US4 scenario 4, FR-022).
8. As Member 2 (viewer), open the dashboard. Expect the number and status, and no header name or value anywhere in the response (US4 scenario 7, FR-024).
9. Duplicate the dashboard as Member 2. Expect the copy's widget to fetch successfully, and no endpoint to show the header value to Member 2 (edge case, FR-024).

Check: `grep` the API responses and the browser network tab for the header value. It must not appear.

### V6: Public page and embed (US5, FR-033 to FR-041, SC-003, SC-006, SC-007)

1. As Member 1, turn on public access. Copy the public link and the embed code (US5 scenario 1, FR-034).
2. Open the public link in a private browser window with no login. Expect every widget read-only, no filters, no drill-in (US5 scenario 2, FR-035).
3. Expect the table widget to show only a row count (US5 scenario 3).
4. Scan the public JSON responses. Expect no work-item titles, comments, emails or other contact details. Chart labels show display names only (FR-036, SC-006).
5. Expect PNG download only, and no CSV on public pages (FR-037).
6. Paste the embed code into a test HTML page on another origin. Expect the dashboard to load and to be framable (`frame-ancestors`, research and contracts/public-and-embed.md §4).
7. Press **Rotate link**. Expect the old link and the pasted embed to show "This dashboard is unavailable", and the new link to work (US5 scenario 5, FR-038).
8. Turn public access off. Expect the public page and every embed to show unavailable within a minute (US5 scenario 6, SC-007, FR-039).
9. Turn public access on again. Expect embeds copied before the off to stay unavailable (FR-039).
10. Tamper with a token in the URL. Expect unavailable with no data (FR-041, edge case).
11. As a workspace admin, set **Dashboards → Allow public dashboards** off. Expect the option to be unavailable with an explanation, and an existing public link to stop working (US5 scenario 8, edge case).

### V7: Presentation mode (US6, FR-008)

1. As a viewer, open **Present**. Expect full screen with navigation hidden (US6 scenario 1).
2. Change a source value and leave presentation mode open. Expect the widget to update within 5 minutes (US6 scenario 2).
3. Exit presentation mode. Expect personal filters to be kept (US6 scenario 3).

### V8: Limits and concurrency (FR-005, edge cases)

1. Add 24 widgets, then try a 25th. Expect `400` with `widget_limit`.
2. Open the same widget in two browsers as two editors. Save in both. Expect the later save to win, and the earlier editor to see "widget changed since you opened it" (edge case, R11).

### V9: Performance checks (SC-001, SC-002, SC-003)

1. Build a 12-widget dashboard. Run 300 concurrent opens within one minute (load tool of choice). Expect 95% within 800 ms.
2. Run the same test during a simulated Monday 09:00 peak. Expect 90% of widget views served from cache (`cached: true` in the data response).
3. Load an embed from 300 concurrent visitors. Expect 95% within 300 ms.

## 4. Automated checks

```bash
# Backend: full suite (includes new unit and contract tests)
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Backend subset: dashboards only
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k dashboard

# Repo checks
pnpm check
pnpm check:lint
pnpm check:types

# i18n
pnpm --filter=@plane/i18n sync:check
```

Tests named in the plan (`plane/tests/unit/services/dashboard/`, `plane/tests/contract/app/test_dashboard_*_app.py`, `plane/tests/contract/space/test_dashboard_public_*.py`) cover the permission matrix, limits, public scan for SC-006, epoch rules and DST schedules.

## 5. Teardown

```bash
docker compose -f docker-compose-test.yml down -v
```

## 6. Known gaps to verify manually

- The digest renderer image size and memory per render (research R8 risk).
- Privacy review of digest CSVs sent to external recipients (research §4, item 2).
- Embed framing in the three named hosts (Confluence, Notion, Google Sites), which change their policies over time.
