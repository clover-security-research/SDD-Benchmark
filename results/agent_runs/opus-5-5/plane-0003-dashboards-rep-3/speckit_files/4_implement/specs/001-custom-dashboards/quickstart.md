# Quickstart & Validation Guide: Custom Workspace Dashboards

**Feature**: `001-custom-dashboards` | **Plan**: [plan.md](./plan.md)

This guide is for checking the feature from start to finish once it is implemented. It does not
describe how to implement it. Request and response shapes are in [contracts/](./contracts/), and
entities and rules are in [data-model.md](./data-model.md).

## Prerequisites

- Docker and Docker Compose, Node (version from `.nvmrc`/`package.json` engines), pnpm, and uv at the
  `required-version` from `apps/api/pyproject.toml`.
- One-time setup: `./setup.sh` creates `apps/api/.env`.
- Local email sink: the local compose stack's mail catcher, or set `EMAIL_HOST` to a MailHog/Mailpit
  container (`docker run -p 1025:1025 -p 8025:8025 axllent/mailpit`).
- A public JSON endpoint to use for external metrics, for example
  `docker run -p 8088:80 kennethreitz/httpbin` exposed through a public tunnel, or any public JSON URL.

## 1. Automated checks

```bash
# Backend: dashboards subset, then the full suite
docker compose -f docker-compose-test.yml run --rm --build api-tests \
  pytest -m "unit or contract" -k "dashboard or url_security or embed or digest"
docker compose -f docker-compose-test.yml up --build --abort-on-container-exit --exit-code-from api-tests
docker compose -f docker-compose-test.yml down -v

# Migration lockfile consistency
cd apps/api && uv run python manage.py makemigrations --check --dry-run && cd -

# Frontend packages
pnpm turbo run test --filter=@plane/blocks --filter=@plane/services --filter=@plane/utils
pnpm check            # format, lint, types
pnpm --filter=@plane/i18n sync:check
```

**Expected**: everything passes. The security-critical suites must be included and green:

| Suite | Proves |
|---|---|
| `tests/unit/utils/test_dashboard_external_fetch.py` | SC-008: loopback, metadata, private-unless-allowlisted, DNS rebinding, redirect to private, header stripped on cross-origin redirect, 10 s timeout, 1 MB cap |
| `tests/contract/app/test_workspace_dashboard_permissions.py` | FR-005 matrix (one case per cell) and 404 on denied direct links (FR-006) |
| `tests/contract/app/test_workspace_dashboard_visibility.py` | FR-015/016: member-of-A-only, guest own-only, cache never crosses scopes or audiences |
| `tests/contract/space/test_public_dashboard_leaks.py` | SC-007: forbidden-key scan on every public, embed and viewer response |
| `tests/unit/utils/test_dashboard_embed_token.py` | FR-044: tamper, `alg=none`, expiry, wrong workspace, old generation |
| `tests/unit/utils/test_dashboard_schedule.py` | FR-033: DST transitions (Europe/Warsaw), monthly day 31 in February, weekly with no days refused |

## 2. Run locally

```bash
pnpm install
docker compose -f docker-compose-local.yml up -d     # API :8000, worker, beat, redis, postgres
pnpm dev                                             # web :3000, admin :3001, space :3002
```

Enable the feature for your workspace: open admin (:3001) → **Dashboards**, then turn on the
`dashboards` feature for the workspace. Or set `DASHBOARDS_ENABLED_BY_DEFAULT=1` in `apps/api/.env`.

Create test users: workspace admin **Lena**, member **Tomasz**, member **Mia** (project A only), and a
guest **Gus** in project A with `guest_view_all_features = false`. Create projects **A** and **B**,
with work items in both, including a few created by Gus.

## 3. Manual scenarios

Each scenario lists the spec story it checks and the expected result.

| # | Steps | Expected |
|---|---|---|
| 1 | As Lena: sidebar → Dashboards → empty state → *Create* "EMEA Ops". Add bar (A+B, work items by state, priority ≥ high), number (overdue), table (10 oldest open), then drag/resize and reload. | Counts match the Analytics/work-item lists; layout persists (US1-AS1,2,4,5). |
| 2 | Add widgets up to 24, then try a 25th. | Refused with the limit message (US1-AS3). |
| 3 | As Gus, try to create a dashboard. | No create action; API returns 403 (US1-AS6). |
| 4 | Lena sets access to *Workspace*. Mia opens it, changes the date range, and downloads CSV. | Only A's numbers and rows appear. Lena's view is unchanged (US2-AS1,3,4). |
| 5 | Gus opens it. | Counts cover only Gus's own work items in A. No edit controls (US2-AS2, US3-AS2). |
| 6 | Mia clicks a bar. | The work-item list is filtered to that segment and contains only A's items (US2-AS5). |
| 7 | Open `/…/dashboards/<id>/present` and leave it for over 5 minutes, then remove Mia from A. | It auto-refreshes, and after the next refresh A disappears for Mia (US2-AS6,8). |
| 8 | Set access to *Private* and add Tomasz as editor. As Tomasz, open the project picker, then try to delete. | The picker shows only projects Tomasz shares with Lena. Delete is refused (US3-AS3,4). |
| 9 | Transfer ownership to Tomasz. | Tomasz is owner and Lena is editor (US3-AS6). |
| 10 | Add a weekly digest a few minutes ahead with Mia plus one external address. Check the recipient summary, save, and wait. | Both emails arrive within 2 minutes in Mailpit, with inline images, numbers, and a table CSV. A send record exists (US4-AS1,7). |
| 11 | Click the unsubscribe link in the external email, confirm, then *Send now* twice. | Only that address is skipped. The second *Send now* is refused for 5 minutes (US4-AS4,5). |
| 12 | Add an external metric widget pointing at a public JSON URL, with header `Authorization: Bearer x` and path `$.slideshow.slides[0]`, then fix the path to a number. *Test connection*, save, reload, and inspect the network responses. | The number shows. No response contains `Bearer x` (US5-AS1,2). |
| 13 | Change the URL host and save without re-entering the header. | `header_value_required` (US5-AS3). |
| 14 | Try the URLs `http://127.0.0.1/`, `http://169.254.169.254/latest/meta-data/`, `http://localhost/`, and a public URL that 302s to `http://10.0.0.1/`. | All are refused before any connection is made (US5-AS4,5). |
| 15 | Turn on public access. Open the link and an embed (`embed_html` in a local `file://` page) while signed out. | Charts and totals render. Tables show only a count. There is no CSV and no drill-in. A browser devtools search for any work-item title or email finds nothing (US6-AS1–3). |
| 16 | *Rotate link*, then turn public access off. | The old link and old embed stop within 60 seconds. A fresh embed code request is refused while off (US6-AS4,6). |
| 17 | Admin: turn off *Enable public dashboards*, and turn off *Enable external metric widgets*. Workspace: turn off *Allow public dashboards*. | Public pages stop. External widgets show as disabled. The toggle is unavailable (US7-AS2, US5-AS8). |
| 18 | Set `DASHBOARD_PERMITTED_INTERNAL_RANGES=10.20.0.0/16` in admin, then add internal source `10.20.0.0/16`, then `10.30.0.0/16`. | The first is accepted and the second is refused with an explanation (US7-AS1). |
| 19 | Check *Settings → Dashboards → Activity*. | Create, share, ownership, and public on/off/rotate entries appear with actor and time (US7-AS3). |
| 20 | Turn off the `dashboards` feature for the workspace. | The sidebar entry, pages, public page, and digest sends are all unavailable (US7-AS4). |

## 4. Performance validation (pre-beta, not in CI)

- Seed with `python manage.py seed_dashboards --workspaces 50 --dashboards 400 --widgets 12`. This is a
  management command delivered with the feature.
- Load a 12-widget dashboard with 300 virtual users in one minute (Locust script
  `apps/api/plane/tests/perf/dashboards_locustfile.py`). **Target**: p95 for all widgets under 800 ms
  (SC-002), and cache hit ratio of at least 90 % in the `dashboards.widget.cache_hit` metric (SC-003).
- Embed load (token verify, share state, cached data). **Target**: p95 under 300 ms (SC-005).
- Refresh tick with 20,000 dashboards whose `last_opened_at` falls in the last 24 h. **Target**:
  `dashboards.refresh.cycle_ms` under 300 000 (SC-004).

## 5. Implementation validation record (2026-12-12)

### Automated checks

- Full backend suite (`docker compose -f docker-compose-test.yml …`): **2253 passed, 1 skipped**. The skip is
  the palette-sync check in `test_dashboard_render_png.py`, which needs `packages/constants` and is skipped
  inside the API container (only `apps/api` is mounted). It passes when run on the host checkout.
- `uv run ruff check .` is clean, and `makemigrations --check --dry-run` reports no changes.
- Frontend: Vitest suites for `@plane/utils`, `@plane/services` and `@plane/blocks`; type checks for
  web/space/admin; production builds of web, space and admin.

### How the manual scenarios were covered

The browser scenarios in §3 were not clicked through: this environment has no browser or mail sink.
The server behaviour behind each scenario is covered by contract and unit tests:

| Scenarios | Covered by |
|---|---|
| 1–3 | `contract/app/test_workspace_dashboard_crud.py`, `_widgets.py`, `_data.py` |
| 4–7 | `contract/app/test_workspace_dashboard_visibility.py`, `_viewer_actions.py`, `_viewer_shape.py`, `unit/bg_tasks/test_workspace_dashboard_refresh.py` |
| 8–9 | `contract/app/test_workspace_dashboard_permissions.py`, `_project_rule.py`, `_sharing.py` |
| 10–11 | `contract/app/test_workspace_dashboard_digests.py`, `unit/bg_tasks/test_workspace_dashboard_digest.py`, `unit/utils/test_dashboard_digest_email.py`, `contract/space/test_public_dashboard_unsubscribe.py` |
| 12–14 | `contract/app/test_workspace_dashboard_external.py`, `unit/utils/test_dashboard_external_fetch.py`, `unit/utils/test_url_security.py` |
| 15–16 | `contract/space/test_public_dashboard_leaks.py`, `_access.py`, `unit/utils/test_dashboard_embed_token.py` |
| 17–20 | `contract/app/test_workspace_dashboard_settings.py`, `_instance_admin.py`, `_activity.py` |

### Deviations

- **Unsubscribe tokens** (research R-12): the token is `HMAC(SECRET_KEY, recipient id)`, not a stored
  random value, so each send can rebuild it. Only its SHA-256 is stored, and lookup is unchanged.
- **Public serializer path**: `apps/api/plane/space/serializer/dashboard.py` (the existing singular
  `serializer/` package), not `space/serializers/`.
- **Operator notes**: added to `apps/api/tests/RUNNING_TESTS.md`, the file that exists, not
  `apps/api/plane/tests/RUNNING_TESTS.md`.
- **Public widget keys**: an HMAC of the dashboard id, public generation and widget id, truncated to 16 hex
  characters. A key is stable between page loads but changes when the link is rotated.
- **Drill-in** (scenario 6): the all-work-items view already ignored URL query filters. It now turns the
  drill-in `?filters=` parameter into a filter expression (`drillInFiltersToRichFilters` in
  `@plane/utils`). The view has no rich filter for `completed_at`, so drilling into a *completed at*
  date segment keeps the project, priority, label and assignee filters but not the date.
- **Space not-shared view**: a refused public or embed request shows the not-shared view in place. The
  `dashboards/not-shared` route still exists for direct links.
- **Local test stack**: on hosts where RabbitMQ cannot read its cookie on a root-owned tmpfs, run with an
  override that drops the `test-mq` tmpfs (`tmpfs: !reset []`). The repository compose file is unchanged.
