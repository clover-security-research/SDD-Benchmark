# Quickstart & Validation Guide: Custom Workspace Dashboards

**Feature**: `001-custom-workspace-dashboards` | **Plan**: [plan.md](./plan.md)

This guide shows how to check, end to end, that the feature works and that its safety rules hold. It points to the contracts and the data model instead of repeating them:

- [contracts/app-api.md](./contracts/app-api.md)
- [contracts/public-api.md](./contracts/public-api.md)
- [contracts/tokens.md](./contracts/tokens.md)
- [contracts/settings.md](./contracts/settings.md)
- [contracts/ui-routes.md](./contracts/ui-routes.md)
- [data-model.md](./data-model.md)

## 1. Prerequisites

- Node ≥ 22.22, pnpm 11 (`packageManager` in the root `package.json`), Docker, and uv at the `required-version` in `apps/api/pyproject.toml`.
- Run `./setup.sh` once, which creates `apps/api/.env`.
- Add the new dependencies with the repository tooling:
  - `cd apps/api && uv add matplotlib==<pinned>`, then commit `pyproject.toml` and `uv.lock`.
  - Add `react-grid-layout` and `html-to-image` to the `catalog:` in `pnpm-workspace.yaml`.
- Generate the migration with `cd apps/api && uv run python manage.py makemigrations db -n workspace_dashboards`, and commit the migration together with `migrations_lockfile.txt`.

## 2. Run the stack

```bash
docker compose -f docker-compose-local.yml up -d     # API :8000, worker, beat, redis, postgres, mailhog-style SMTP if configured
pnpm dev                                              # web :3000, admin :3001, space :3002
```

Enable the feature for a test workspace:

```bash
docker compose -f docker-compose-local.yml exec api uv run python manage.py dashboards_feature --workspace acme --enable
```

Seed three users in workspace `acme`:

- `owner@` (member of projects A and B)
- `member@` (member of A only)
- `guest@` (guest in A, where `guest_view_all_features = false`)

Give each project work items from different creators. The fixtures in `apps/api/plane/tests/factories.py` can create these.

## 3. Automated checks (must pass)

```bash
# Backend: unit + contract suites for the feature
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m "unit or contract" -k dashboard

# Full backend suite (CI parity)
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests

# Frontend units (widget frame, helpers)
pnpm turbo run test --filter=@plane/blocks --filter=@plane/utils

# Repo checks: format, lint, types, i18n parity, migration lockfile
pnpm check
pnpm --filter=@plane/i18n sync:check
```

The test files and what each one proves:

| Test file (under `apps/api/plane/tests/`) | Proves |
|---|---|
| `unit/utils/dashboards/test_visibility.py` | Scope narrowing and guest-restricted fingerprints (FR-017, FR-018) |
| `unit/utils/dashboards/test_cache_keys.py` | Key contains version, filters, surface and scope. A config edit bumps the version (FR-019) |
| `unit/utils/dashboards/test_external_fetch.py` | Blocks loopback, link-local and metadata addresses, and private addresses unless allow-listed. Loopback in the allow-list is still blocked. DNS-rebind is pinned. Covers 5 redirects, cross-origin header stripping, the 1 MB cap and the 10 s deadline (FR-026–FR-029, SC-009) |
| `unit/utils/dashboards/test_secret_box.py` | Encrypt and decrypt round-trip, and strict failure |
| `unit/utils/dashboards/test_schedule.py` | DST gap and overlap, monthly day 31, weekly days (edge cases) |
| `unit/utils/dashboards/test_public_projection.py` | Allow-list projection and assignee relabelling (FR-046) |
| `unit/utils/dashboards/test_tokens.py` | Embed sign, expiry, generation mismatch. Unsubscribe MAC |
| `contract/app/test_dashboard_permissions_app.py` | Every row of the FR-007 matrix × role (FR-006, FR-007) |
| `contract/app/test_dashboard_widgets_app.py` | 24-widget limit, project-picker intersection, save refusal (FR-009, FR-016) |
| `contract/app/test_dashboard_data_visibility_app.py` | Owner, member-of-A and restricted guest each get their own numbers. CSV and drill-in follow the same rules (SC-007) |
| `contract/app/test_dashboard_external_secret_app.py` | Header never in GET, list, duplicate, activity or public responses. Origin change discards it (FR-024, FR-025, FR-031) |
| `contract/app/test_dashboard_digest_app.py` | Limits, subject rules, send-now throttle, pause when the owner leaves, CSV only for fully-entitled members (FR-034–FR-042) |
| `contract/app/test_dashboard_public_contract.py` | Negative assertions from public-api.md, uniform 404, revocation within the TTL (FR-046–FR-050, SC-008, SC-010) |

## 4. Manual end-to-end scenarios

Each scenario matches a user story in the spec. Expected results are stated so they can be checked.

### S1: Build and view with own visibility (US1)

1. As `owner@`, open `/acme/dashboards` and choose **New dashboard** "EMEA Ops". **Expect**: access is *Private*.
2. Add a Bar widget (projects A and B, group by state, priority ≥ high), a Number widget (overdue) and a Table widget (oldest 10 open). Drag and resize them, then reload. **Expect**: the layout is unchanged.
3. Add widgets up to 24, then try a 25th. **Expect**: a toast saying the limit is 24, and the API returns `400 WIDGET_LIMIT_REACHED`.
4. Set access to *Workspace*, then open the dashboard as `member@`.
   - **Expect**: the totals exclude project B.
   - **Expect**: the "Some projects are not included" note appears, and no project name is shown.
5. Open the dashboard as `guest@`. **Expect**: counts cover only the items `guest@` created in A.
6. As `member@`, change the priority filter and reload. Then open the dashboard as `owner@`. **Expect**: the owner's saved filters are unchanged.
7. As `member@`, click a bar. **Expect**: the drill-in modal lists only visible items, and each opens the normal work-item peek.

### S2: Share and co-edit (US2)

1. As the owner, add `member@` as an editor. **Expect**: the project picker lists only A.
2. As `member@`, replay the widget-create request with project B, using DevTools or `curl`. **Expect**: `400 PROJECT_NOT_ACCESSIBLE`.
3. Try to add `guest@` as an editor. **Expect**: `400 GUEST_CANNOT_EDIT`.
4. Remove `member@` and refresh their open tab. **Expect**: their next request returns 404.
5. Transfer ownership to `member@`.
   - **Expect**: the old owner now appears as an editor.
   - **Expect**: an activity entry appears in Settings → Dashboards.
6. As `guest@`, look for *Duplicate*. **Expect**: it is absent (research R-21). As another member, duplicate the dashboard. **Expect**: a private "(copy)" dashboard is created.

### S3: Download and inspect (US3)

1. Use *Download CSV* on the Table widget as `member@`. **Expect**: the columns are ID, Title, State, Assignee and Due date, with only visible rows.
2. Give a work item the title `=HYPERLINK("http://x")` and export again. **Expect**: the cell opens as text in a spreadsheet application.
3. On the public page (S6), open the ⋯ menu. **Expect**: only *View as table* and *Download PNG* are offered.

### S4: External metric (US4)

1. Add an External widget with `https://httpbin.org/json`, path `$.slideshow.slides[0]` (not a number). **Expect**: Test connection shows the status and the body excerpt, then a `path_not_numeric` error.
2. Use a numeric endpoint with header `X-Api-Key: s3cret` and save. Reload the editor.
   - **Expect**: the header shows "Value stored".
   - **Expect**: `s3cret` appears nowhere in the network responses.
3. Change the host and save without entering a value. **Expect**: "Credentials needed".
4. Try these URLs:
   - `http://127.0.0.1/`
   - `http://169.254.169.254/latest/meta-data/`
   - `http://10.0.0.5/`
   - `http://user:pw@example.com/`
   - a public URL that 302-redirects to `http://127.0.0.1/`

   **Expect**: each one is refused with `BLOCKED_DESTINATION` or `INVALID_URL`, and no connection is made. Check this with the worker logs.
5. As instance admin, enable *Allow workspace internal sources*. As workspace admin, add `10.20.0.0/16` and `127.0.0.0/8`.
   - **Expect**: `127.0.0.0/8` is rejected.
   - **Expect**: a widget on `10.20.4.7` fetches.
6. Make the source fail. **Expect**:
   - The editor sees the status and an excerpt in the tooltip.
   - `member@` (viewer) and the public page see only "Couldn't refresh, showing value from …".
7. Run Test connection 11 times in one minute. **Expect**: `429`.

### S5: Digests (US5)

1. Create the digest "Every Monday 08:00 Europe/Warsaw" with two members and one external address. Try a 6th digest and a 21st external address. **Expect**: both are refused.
2. Click **Send now**. In the SMTP sink, **expect**:
   - one email per recipient
   - inline images and numbers
   - no work-item titles
   - a CSV attached only for the member who can see all of the table's projects
   - a unique unsubscribe link and a `List-Unsubscribe` header
3. Open the external recipient's unsubscribe link in a private window. **Expect**: a confirmation page. Send now again. **Expect**: no email to that address, and the others are unaffected.
4. Remove the owner from the workspace and set the digest's `next_run_at` to now. **Expect**:
   - Nothing is sent.
   - The digest shows *Paused: owner must be transferred*.
   - The send log has `outcome=paused`.
5. Click Send now 6 times within an hour. **Expect**: the 6th returns `429`.

### S6: Public page and embed (US6)

1. As the owner, turn on **Public access**, then copy the link and the embed code.
2. Open the link and the embed in an external HTML page (`<iframe>`).
   - **Expect**: the embed renders.
   - **Expect**: the public page refuses to be framed by another origin.
3. Inspect the public JSON. **Expect**: it passes the negative assertions in [public-api.md](./contracts/public-api.md#negative-assertions-contract-tests), assignees appear as "Assignee n", and Table widgets show only a row count.
4. Click **Rotate link**. Within 60 s, **expect** both the old link and the old embed to show "This dashboard is not available".
5. Turn public access off, or turn off the workspace or instance switch, or disable the feature flag. **Expect**: every public surface stops within 60 s.
6. Tamper one character of the embed token. **Expect**: the same generic message, and the same 404 body as an unknown link.

### S7: Presentation mode (US7)

1. Start **Present** as `member@`. **Expect**: no app chrome, and a `data/` request every 5 minutes in DevTools.
2. Remove `member@` from the dashboard. **Expect**: at the next refresh the screen shows the no-access message and no data.

## 5. Performance checks (staging)

| Target | How |
|---|---|
| SC-002: p95 under 800 ms for a 12-widget load with 300 viewers per minute | k6 script `POST …/data/` with 300 virtual users over 60 s, three visibility scopes |
| SC-003: cache hit rate of at least 90% at peak | Redis `INFO stats` keyspace hits and misses for `dash:res:*`, sampled during the k6 run after a warm-up cycle |
| SC-004: p95 under 300 ms for embeds | k6 against `GET /api/public/dashboards/embed/{token}/` with a warmed cache |
| SC-005: 99% of digests within 2 minutes | Seed 1,000 digests due in the same minute. Compare send log `created_at` minus `next_run_at` |
| SC-006: warm-up of 20,000 dashboards within 5 minutes | Seed 20,000 recently opened dashboards and time `warm_recent_dashboards` from start to the last subtask |
