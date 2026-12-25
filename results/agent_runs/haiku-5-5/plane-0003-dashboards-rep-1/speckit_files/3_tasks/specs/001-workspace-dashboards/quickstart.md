# Quickstart: Validate Workspace Dashboards

**Feature**: `001-workspace-dashboards` | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

This is a run and validation guide. It shows how to start the stack, what to check, and what outcome proves each user story works. It does not contain implementation code. Endpoint details are in [contracts/app-api.md](./contracts/app-api.md), [contracts/public-and-embed.md](./contracts/public-and-embed.md) and [contracts/digest-email.md](./contracts/digest-email.md). Entities are in [data-model.md](./data-model.md).

## Prerequisites

- Docker and Docker Compose; pnpm and Node (versions in the repo's `package.json`).
- Python 3.12 with `uv` at the version in `apps/api/pyproject.toml` (`required-version`).
- One-time setup from the repository root: `./setup.sh` (generates `apps/api/.env`).
- Test SMTP sink for digest checks (for example a local catch-all SMTP server on a spare port; configure the instance's SMTP settings to point to it).
- A test JSON HTTP endpoint that requires a header and returns a number at a known path, reachable from the API container. Run one on the host and add its address to Internal sources when testing the private-network path.
- Test accounts in one workspace: an admin, two members (A and B), and one guest. Projects: P1 (members A and B), P2 (member B only). The guest is in P1 only.

## 1. Set up and run

```bash
# repo root
pnpm install
cd apps/api && uv sync && cd -
docker compose -f docker-compose-local.yml up -d        # API on :8000 with Celery worker and beat
pnpm dev                                               # web :3000, admin :3001, space :3002, live :3100
```

**Expected**: The dashboards sidebar item appears in the workspace when the `dashboards` workspace flag is on (default on). Instance settings show `ENABLE_PUBLIC_DASHBOARDS` and `ENABLE_EXTERNAL_METRIC_WIDGETS`, both on.

## 2. Migrations

```bash
cd apps/api && uv run python manage.py makemigrations --check --dry-run
```

**Expected**: No pending migrations. `migrations_lockfile.txt` matches the migration graph (the CI check `migration-check.yml` enforces this).

## 3. Automated checks

```bash
# Backend unit and contract tests, containerized
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m "unit or contract"
# Full backend suite before merge
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
# Frontend and shared packages
pnpm check
pnpm --filter=@plane/i18n sync:check
```

**Expected**: All pass. The Analytics regression tests still pass after the visibility-rule extraction (research R-1).

## 4. Validate by user story

### US1: Build a dashboard and see project visibility respected

1. As member A, create a dashboard "Ops test" with a name, description and icon.
   **Expected**: A is owner; the dashboard appears in A's list.
2. Add a Bar chart over P1 and P2, grouped by state. Add a Number widget over P1 and P2. Add a Table with three columns and limit 50.
   **Expected**: Widgets render; the Table shows at most 50 rows and only the chosen columns.
3. Open the dashboard as B (member of P1 and P2). Note the Number total T_B.
4. Open the dashboard as the guest (member of P1 only). Note the Number total T_G.
   **Expected**: T_B − T_G equals the number of work items in P2 that match the widget filters. The guest sees no P2 names or titles.
5. Apply a priority filter at dashboard level. **Expected**: All three Plane-data widgets update.
6. As B, change a filter in the viewer. Then open the dashboard as A. **Expected**: A sees the saved filters, not B's change (FR-007).
7. Click a Bar slice in the app. **Expected**: Lands on a filtered work-item list that matches the slice.

### US2: Sharing and co-editors

1. Set access to Specific people; add B as viewer and the guest as viewer; add a member as editor.
   **Expected**: The guest can open it and sees only P1 data (US2 scenario 2).
2. As a viewer, try to add a widget through the API.
   **Expected**: 403, nothing changes (US2 scenario 5).
3. As the editor, add, reorder and delete a widget.
   **Expected**: Changes are saved and visible to others on refresh.
4. Transfer ownership to the editor (as owner). **Expected**: Editor becomes owner; previous owner becomes editor.
5. Set access to Private. Reload as the guest and as B. **Expected**: Both get 404 on their next request (FR-043).
6. Set access to Workspace. As the guest, open the dashboard. **Expected**: Visible without a seat (US2 scenario 3).

### US3: External metric widget

1. Create an External metric widget pointing at the test endpoint, with a header and a path. Press Test connection.
   **Expected**: HTTP status and up to 4 KB of body are shown within 10 s (SC-008). Header stays filled when the path is changed (US3 scenario 2).
2. Save. **Expected**: Value shows.
3. Try to save `http://localhost:…`. **Expected**: Refused with a clear message (US3 scenario 3).
4. Try to save a private address not in Internal sources. **Expected**: Refused (US3 scenario 5). Add it to Internal sources and save again. **Expected**: Allowed (US3 scenario 4).
5. Add `127.0.0.1` to Internal sources. **Expected**: Rejected by the settings validation (research R-5). Also confirm a fetch to loopback is refused even if listed.
6. Make the endpoint fail (stop it or return 500). Wait for the next refresh. **Expected**: Last good value stays; warning badge shows; tooltip gives status and excerpt (US3 scenario 6).
7. As a viewer, on the page and via the API, check the header name and value are absent (FR-025; US3 scenario 7).

### US4: Digests

1. Create a daily digest set to fire in 2 minutes, with one member and one external address.
   **Expected**: Each recipient receives an email within 2 minutes of the scheduled time (SC-004).
2. Open the email. **Expected**: Light-theme pictures of Number, Bar and Pie widgets; numbers in the text; one CSV attached for the Table; an unsubscribe link.
3. Press Send now. **Expected**: Every recipient receives it at once; a delivery record exists with trigger `manual` (FR-033).
4. Click the external recipient's unsubscribe link. Send again. **Expected**: That recipient is not sent the digest; the member still is (SC-011).
5. Try a sixth digest on the dashboard, and a 21st external address. **Expected**: Both refused (US4 scenarios 5 and 6).
6. Check DST: a digest set at a local time that does not exist on the spring-forward date is sent once, at the first valid instant after the change (spec edge case).

### US5: Public page and embed

1. As owner, turn on Public access. Confirm the dialog mentions that totals include all of the owner's projects.
2. Open the public link in a logged-out browser. **Expected**: Charts and totals; no work-item titles, comments or people's names or emails (FR-038; SC-006).
3. Load the embed code in a test HTML page. **Expected**: The iframe loads the dashboard.
4. Rotate the link. **Expected**: Old link and the earlier embed code show "not available"; new link works (US5 scenario 5).
5. Turn Public access off. **Expected**: Public page and embeds show "not available" within 1 minute (SC-007).
6. Simulate a 365-day-old embed token (set the clock or use a test-only token issue time). **Expected**: Refused; the editor can copy a fresh code (US5 scenario 7).
7. In the workspace settings turn off Allow public dashboards, then try to turn Public access on. **Expected**: Unavailable with an explanation (US5 scenario 8).
8. Measure the embed load time over 20 requests. **Expected**: p95 under 300 ms when snapshots exist (SC-005).

### US6: Duplicate and presentation mode

1. As viewer B, duplicate the dashboard. **Expected**: The copy is owned by B; all widgets are present with their settings; digests, public access and other people's roles are not carried over (US6 scenario 1; FR-008).
2. Check the duplicated external metric widget. **Expected**: Header is kept for the new owner's editors and not shown to viewers (US6 scenario 2).
3. Open presentation mode. **Expected**: Full screen, navigation and editing controls hidden, data refreshes every 5 minutes (US6 scenarios 3 and 4; FR-009).

## 5. Performance checks (before GA)

| Check | Target | Source |
|---|---|---|
| 12-widget dashboard load with 300 concurrent openers | p95 < 800 ms | SC-002 |
| Share of widget views served from results during peak | ≥ 90% | SC-003 |
| Embed p95 | < 300 ms | SC-005 |
| Test connection | ≤ 10 s | SC-008 |
| Full refresh of 20,000 active dashboards | ≤ 5 min | SC-010 |

Run these with the repository's load tooling against the test stack, after phase 8 in plan.md.

## 6. Security review checkpoints

- **Public and embed boundary** (FR-038): run the public response through the allow-list tests; confirm zero work-item titles, comments or person fields in every public and embed response (SC-006).
- **SSRF**: attempt redirects from the test endpoint to a loopback and to a link-local address; both must be refused, including when listed in Internal sources (FR-020, FR-022, research R-5).
- **Digest CSV to external recipients** (research R-9): confirm the decision with the security reviewer before GA. The spec's fallback is a single-function change.
- **Header secrecy** (FR-025): search all viewer, public and embed responses for the header name and value. Expect no matches.

## 7. Clean up

```bash
docker compose -f docker-compose-test.yml down -v
docker compose -f docker-compose-local.yml down
```
