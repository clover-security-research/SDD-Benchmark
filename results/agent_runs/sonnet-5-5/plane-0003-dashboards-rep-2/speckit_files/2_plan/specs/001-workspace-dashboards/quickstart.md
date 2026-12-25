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
