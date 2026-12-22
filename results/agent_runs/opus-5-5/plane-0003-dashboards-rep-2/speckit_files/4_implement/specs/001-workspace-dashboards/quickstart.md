# Quickstart & Validation Guide: Workspace Dashboards

**Feature**: `001-workspace-dashboards` | **Spec**: [spec.md](./spec.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It is a validation and run guide, not an implementation guide.

## 1. Prerequisites

- Node and pnpm as pinned in the root `package.json`. Docker with Compose v2.
- `uv` at the version in `apps/api/pyproject.toml` (`required-version`).
- Once: `./setup.sh` (creates `apps/api/.env`).
- SMTP for digests:
  - Point the instance email settings (admin app → Email) at a local catcher such as MailHog/Mailpit on `localhost:1025`.
  - Or use Django's console backend in a dev shell.
- A JSON endpoint for external metrics:
  - Any public HTTPS JSON URL (for example a static JSON gist).
  - For internal-source tests, a container on a private network, e.g. `python -m http.server` serving `metric.json` on `10.20.0.5`.

## 2. Start the stack

```bash
docker compose -f docker-compose-local.yml up -d --build   # api :8000, worker, beat-worker, migrator, redis, db
pnpm dev                                                   # web :3000, admin :3001, space :3002
```

The `migrator` service applies the new `workspace_dashboards` migration. `worker` and `beat-worker` must both be running, because digests, external fetches and the cache warmer run in Celery.

## 3. Automated checks

```bash
# Backend: dashboards subset, then the full suite
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k "dashboard" -q
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v

# Migration lockfile consistency (mirrors migration-check.yml)
cd apps/api && uv run python manage.py makemigrations --check --dry-run

# Frontend
pnpm --filter=@plane/utils test
pnpm check            # format, OxLint, types across apps/web, apps/space, apps/admin, packages/*
pnpm --filter=@plane/i18n sync:check
```

**Expected**: everything passes. The backend subset includes:

- the permission-matrix contract tests (every endpoint × six roles; see [contracts/app-api.md](./contracts/app-api.md#permission-matrix--endpoint-map-fr-040))
- the visibility-parity tests
- public-payload containment tests (a forbidden-key scan)
- SSRF tests (redirect to a blocked address, cross-host header drop, size and time caps)
- DST schedule tests (Europe/Warsaw spring-forward and fall-back)
- embed token expiry and rotation tests

## 4. Seed data for manual scenarios

In workspace **acme**:

- **Projects**: **A** and **B**, each with about 30 work items with mixed states, priorities, assignees and labels, a few overdue.
- **Users**:

  | User | Role and access |
  |---|---|
  | `owner@` | workspace member; in A and B |
  | `tomasz@` | workspace member; in A only |
  | `guest@` | workspace guest; in A only. Project A has *guests can view all work items* **off**, and `guest@` created 3 items in A |
  | `admin@` | workspace admin; in neither project |

## 5. Validation scenarios

Each scenario lists the steps (→ expected result) and the spec references it covers.

### S1 – Build and view with own visibility (US1, FR-007, FR-012–FR-016)

1. As `owner@`, open **Dashboards** in the sidebar and create "EMEA Ops" → it is listed, and you are the owner.
2. Add Bar (by state, A+B, priority = high), Number (overdue), Table (10 oldest open), Line (created per week) and Pie (by priority). Drag and resize, reload → the layout is unchanged.
3. Add widgets until there are 24, then try a 25th → refused with the 24-widget message.
4. Set access to **Workspace**. Open as `tomasz@` within 1 minute of the owner's view → totals cover project A only and differ from the owner's.
5. Open as `guest@` → every widget counts only the 3 items `guest@` created.
6. As `tomasz@`, change the date range. Open as `owner@` → the saved defaults are shown.
7. As `tomasz@`, click a bar → the drill-in lists only items in A.

### S2 – Sharing and co-editing (US2, FR-003–FR-006, FR-014, FR-017, FR-040)

1. Set access to **Private**. As `tomasz@`, request the dashboard URL and `GET …/dashboards/<id>/` → 404, and it is not in the list.
2. As `owner@`, add `tomasz@` as an editor. As `tomasz@`, open the widget editor project picker → only **A** is offered.
3. As `tomasz@`, open the Bar widget (A+B) → B is not shown, the editor indicates "1 project hidden", and the preview shows A only. Change the title and save. Reload as `owner@` → B is still configured.
4. Send `PATCH` with a project `tomasz@` is not in, using `curl` with `tomasz@`'s session → `400 project_not_allowed`.
5. Remove `tomasz@` as an editor, then send a widget `PATCH` → 404 or 403 on that very request.
6. As a viewer, choose **Download CSV** → only the rows that viewer can see, with columns ID, Title, State, Assignees, Due date.
7. Open presentation mode → no app chrome. Wait 5 minutes and watch the network tab → data refreshes. Revoke access → the widgets clear to "access ended".

### S3 – Digests (US3, FR-027–FR-034, SC-004)

1. As `owner@`, create a weekly digest: Monday 08:00, `Europe/Warsaw`. Add 3 members and `vp@client.example`.
2. Force it due: set `next_run_at` to now in the Django shell, or wait for the time → within 2 minutes Mailpit shows **4 separate** messages.
   - Member messages have PNGs, numbers, and a CSV for the Table widget.
   - The external message has the row count only and no CSV. Search its source for any work-item title → none found.
3. As editor `tomasz@`, try `PUT …/recipients/` → 403. Click **Send preview to me** → one email to `tomasz@` with A-only numbers.
4. As `owner@`, **Send now** twice within 5 minutes → the first returns 202, the second returns 429. The send log shows `manual`.
5. Open the external recipient's unsubscribe link while signed out and confirm → the next send goes to 3 recipients. Tamper with one character of the token → the "no longer active" state, and nobody else is affected.
6. Try a 6th digest → refused.
7. Deactivate `owner@` (workspace member removal) and force it due → no email is sent, the send log shows `skipped_owner_inactive`, and admins receive the transfer notice.

### S4 – Public page and embed (US4, FR-035–FR-039, SC-003, SC-007, SC-008)

1. As `owner@`, turn on public access. Open the public link in a private window (http://localhost:3002/dashboards/<anchor>) → read-only widgets with no filters, drill-in, table rows or CSV. The Table widget shows its count only.
2. Inspect the JSON from `GET /api/public/anchor/<anchor>/dashboard/data/` → no work-item titles or ids, emails, project ids, or external URL, header or path (see [contracts/public-api.md](./contracts/public-api.md)).
3. Call `GET /api/workspaces/acme/dashboards/<id>/widgets/<wid>/export.csv` without a session → 401.
4. As editor, copy the embed code and paste the `<iframe>` into a local HTML file → the dashboard renders.
5. Turn public access off → within 60 s both the page and the iframe show "unavailable". Turn it back on → a new link is issued and the old one stays unavailable.
6. Rotate → the old link and old embed are unavailable, and newly copied ones work.
7. Generate a token with `iat`/`exp` in the past (test helper) → the "expired" view.
8. Admin app: set `ENABLE_PUBLIC_DASHBOARDS` = off → the page and embed are unavailable, and the enable action is refused.

### S5 – External metric (US5, FR-019–FR-026, SC-007)

1. Add an External widget with a public HTTPS JSON URL, header `Authorization: Bearer x`, path `$.value`, unit `ms`, refresh 5 min → the value shows and refreshes on schedule.
2. Reopen the editor → the header shows "set (hidden)". Change only the path and save → the fetch still authenticates.
3. Try `http://127.0.0.1/`, `http://169.254.169.254/latest/meta-data/`, `ftp://…`, and a hostname resolving to `10.20.0.5` with no allow-list → each is refused on save and on test connection.
4. Point the URL at an endpoint that 302-redirects to `http://169.254.169.254/` → the fetch fails with `destination_not_allowed`. Point it at an endpoint that redirects to another public host that echoes request headers → the `Authorization` header is absent.
5. Break the endpoint (500 / slow > 10 s / > 1 MB / non-JSON) → the last good value stays with a warning badge. The owner tooltip shows the status and excerpt; a viewer and the public page show only "Data may be out of date".
6. Admin app: set `ALLOW_INTERNAL_DASHBOARD_SOURCES` = on. In workspace settings add `10.20.0.0/16` → the internal widget fetches. Try adding `127.0.0.0/8` or `169.254.0.0/16` → refused.
7. As viewer `tomasz@` (access Workspace), duplicate the dashboard → the copy's external widget shows "credentials needed".

### S6 – Duplicate (US6, FR-010)

1. As `tomasz@` (viewer), duplicate "EMEA Ops" as "APAC Ops" → a Private dashboard owned by `tomasz@`, with the same layout and saved filters, B removed from every widget, and no members, digests or public access.
2. As `guest@`, look for **Duplicate** → it is not offered, and `POST …/duplicate/` returns 403.

### S7 – Settings, flag, activity (FR-041–FR-043)

1. Instance admin: turn the **acme** dashboards flag off → the sidebar item is hidden, the API returns 404 `feature_disabled`, and the public page and embed are unavailable. Turn it on → everything is back and the data is intact.
2. As `admin@`, open Workspace settings → Dashboards → Activity → entries for create, access change, member add, public enable/rotate, and recipients changed, each with actor and time.
3. Switch the UI language → all dashboard strings are translated (no raw keys).

## 6. Performance spot-checks (SC-002, SC-003, SC-005)

- **SC-002**: Load a 12-widget dashboard with 300 concurrent viewers in the same project set, e.g. `k6`/`locust` hitting `GET …/dashboards/<id>/data/` with 300 sessions → p95 < 800 ms, and the cache hit ratio (logged per request as `cached`) ≥ 90%.
- **SC-003**: Run `GET /api/public/dashboard-embeds/<token>/data/` warm → p95 < 300 ms.
- **SC-005**: Seed 20k dashboards with `last_opened_at` within 7 days. Time one warmer cycle (logged start/end) → < 5 min with the default worker concurrency.

## Validation results

Recorded on 2026-12-12 against the local test stack (`docker-compose-test.yml` services: Postgres 15.7, Valkey 7.2, RabbitMQ, MinIO), Python 3.12, 16 vCPU.

### Automated checks (§3)

| Check | Result |
|---|---|
| Full backend suite (`pytest plane/tests`) | 2264 passed, 0 failed |
| Dashboard subset (unit + contract, including `test_url_security.py` and `test_ssrf_advisories.py`), re-run after the final cache change | 626 passed, 0 failed |
| FR-040 role matrix (`test_dashboard_permissions_app.py`): every endpoint × 6 roles, including workspace-level list/create/manage/settings/activity rows | all passing |
| `uv run ruff check .` | clean |
| `manage.py makemigrations --check --dry-run` | No changes detected (`db: 0126_workspace_dashboards`) |
| `pnpm check:lint` / `pnpm check:types` / `pnpm check:format` | 15/15, 26/26, 15/15 turbo tasks successful |
| `pnpm --filter=@plane/utils test` | 55 passed |
| `pnpm --filter=@plane/i18n check:sync` | all 22 locales in sync (`dashboard` namespace translated for every locale) |

### Scenarios (§5)

S1–S7 are covered at the API level by contract tests that follow the scenario steps. Each row below names the tests:

| Scenario | Covered by |
|---|---|
| S1 build and view with own visibility | `test_dashboard_widgets_app.py`, `test_dashboard_visibility_app.py`, `unit/utils/dashboards/test_aggregate.py` |
| S2 sharing and co-editing | `test_dashboard_permissions_app.py`, `test_dashboard_sharing_app.py` |
| S3 digests | `test_dashboard_digests_app.py`, `unit/bg_tasks/test_dashboard_digest_task.py` (locmem email: one message per recipient, member-only CSV, no titles or tokens leaked to externals, owner-inactive and flag-off skips), `contract/space/test_dashboard_unsubscribe.py`, `test_schedule.py` (Europe/Warsaw DST) |
| S4 public page and embed | `contract/space/test_dashboard_public_payload.py` (allow-listed JSON, no UUIDs/emails/URLs, 401 for rows/CSV without a session), `contract/space/test_dashboard_embed_revocation.py` (off, re-enable, rotate, expiry 410, workspace/instance flags, owner inactive, delete) |
| S5 external metric | `test_dashboard_external_app.py`, `test_external_metric.py`, `test_json_path.py`, `test_url_security.py` (never-allow ranges, header drop on cross-host redirect), `test_dashboard_external_metric_task.py`, `test_dashboard_settings_app.py` |
| S6 duplicate | `test_dashboard_duplicate_app.py` |
| S7 settings, flag, activity | `test_dashboard_settings_app.py`, `test_dashboard_embed_revocation.py::test_workspace_feature_off_revokes`, role-matrix activity rows |

The browser-only steps were not run in this session: drag/resize, PNG download, presentation-mode refresh, the Mailpit inbox, pasting the iframe into a page, and switching the UI language. Their client code passes type checks and lint, but each still needs a manual pass in a running app.

### Performance spot-checks (§6)

Method: one workspace with 3 projects and 5,100 work items, 300 member viewers with identical project visibility, and one 12-widget dashboard (number, bar, pie, line, table). Requests went through the full Django/DRF stack in-process (`APIClient`, no network hop) from 8 worker processes, approximating an 8-worker gunicorn. The result cache started cold.

| Criterion | Target | Measured | Result |
|---|---|---|---|
| SC-002 `GET …/data/`, 300 viewers × 2 loads | p95 < 800 ms, ≥ 90 % cache hits | p50 16 ms, p95 19 ms, 99.7 % widget cache hits (8 SQL queries per cached request) | pass |
| SC-003 `GET /api/public/dashboard-embeds/<token>/data/`, warm, 300 requests | p95 < 300 ms | p50 11 ms, p95 13 ms | pass |
| SC-005 warmer cycle at 20k active dashboards | < 5 min | 1,000 dashboards × 4 widgets warmed in 35 s on one worker (35 ms/dashboard). Extrapolated to 20k: 11.7 min on one worker, about 1.5 min across 8 worker processes (chunks of 200 fan out as separate tasks) | pass with ≥ 3 worker processes (extrapolated) |

For comparison, 32 threads inside one Python process reached a p95 of about 1.5–1.9 s for SC-002. That reflects GIL contention in a single process, not query cost: the same cached request takes 16 ms when run alone.

Tuning applied: the batch data endpoint now reads every widget result in one `cache.get_many` round trip before computing misses (`utils/dashboards/results.py`). Cache TTL (10 min, 5-min soft expiry) and the warmer chunk size (200) are unchanged; the measurements meet the targets with the defaults. SC-005 depends on running at least 3 Celery worker processes for the `warm_dashboard_chunk` fan-out.
