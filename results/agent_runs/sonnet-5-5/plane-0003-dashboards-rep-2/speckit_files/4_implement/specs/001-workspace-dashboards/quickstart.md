# Quickstart: Validating Workspace Dashboards

Prereqs: `./setup.sh` once; Docker; `pnpm install`. Enable the flag for a test workspace (`DashboardWorkspaceSettings.is_enabled=True`, via Django shell or the settings endpoint). Contracts: [contracts/](./contracts/). Entities: [data-model.md](./data-model.md).

## 1. Backend suite
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests -k dashboards
```
Must pass: the authorization matrix, scoped cache tests, SSRF tests, digest content tests, and public/embed tests. Teardown: `docker compose -f docker-compose-test.yml down -v`.

## 2. Migrations
```bash
cd apps/api && uv run python manage.py makemigrations db -n dashboards && uv run python manage.py makemigrations --check
```
Commit the migration and the regenerated `migrations_lockfile.txt`.

## 3. Static checks
```bash
pnpm check && pnpm --filter=@plane/i18n sync:check
```

## 4. Manual end-to-end scenarios (`pnpm dev` + API on :8000)
| # | Scenario | Expected |
|---|---|---|
| A | Bar widget over projects A and B. Open as member of A+B, member of A, guest | Totals differ; the A-only user sees no trace of B (spec US1) |
| B | Two scopes load within one minute | Different numbers; check Redis keys differ by scope hash |
| C | Add 25th widget | 422 `widget_limit_reached` |
| D | Remove an editor and open the dashboard again | 404 on next request, including a presentation refresh |
| E | External widget at a local stub. Add header secret, reload editor | Secret masked; `has_secret` only. Break the stub: last value + warning badge; viewer sees generic text |
| F | Point at `http://169.254.169.254/`, a hostname that redirects to `127.0.0.1`, and `10.x` without an Internal source | All refused; `10.x` works after adding its CIDR; metadata/loopback still refused when listed |
| G | Digest to one member and one external address, Send now | Member: PNGs + numbers + CSV; external: aggregate only, no CSV/titles, unsubscribe link works without login, other recipients unaffected |
| H | Enable public access, open page and embed code in an iframe, then turn off / rotate | Both return 404 within 60 s |
| I | Duplicate as a viewer lacking a project and with an external-secret widget | Private copy; project dropped; "credentials required"; no digests or public access |

## 5. Performance spot-check
Seed a 12-widget dashboard and run a load script at 300 concurrent users in one minute: p95 <800 ms (SC-002); embed p95 <300 ms (SC-007); hit rate ≥90% on the second pass.

## Implementation notes / deviations

Verified by automated tests (Docker backend suite, `-k dashboards`, plus `makemigrations --check` and the lockfile; `pnpm check`, `pnpm --filter=@plane/i18n sync:check`):
- A (create/view), B (scope per persona), C (sharing/roles), D (ownership), E (external metrics), F (SSRF refusals), G (digests, external recipient aggregate-only, unsubscribe), H (public/embed revocation) and I (duplicate rules) are covered by the contract and unit tests in `plane/tests/contract/dashboards` and `plane/tests/unit/dashboards`.
- The full persona x endpoint authorization matrix and identical-404 checks are in `test_authorization_matrix.py`.
- Metrics (FR-044) are cache-backed counters in `plane/utils/dashboards/metrics.py` (unit tested; never raise).

Not run manually in a browser/interactive session:
- The UI side of scenarios A-I (drag/resize layout, chart rendering, iframe embed, rendered digest PNGs) and sending real email.
- Section 5 performance: `plane/tests/performance/dashboards_load.py` is provided but was not run against a seeded 12-widget instance with 300 concurrent users, so SC-002/SC-007 and the 90% second-pass hit rate are unmeasured.
- `pnpm build` was not run; type checking (`pnpm check`) passed for web, space, admin and live.
- `ruff format --check` reports 53 pre-existing unformatted files in `apps/api` (e.g. `plane/settings/common.py` was already unformatted at HEAD); none were introduced by this feature.
