# Quickstart: validating Dashboards end to end

Entity and field details: [data-model.md](./data-model.md). Endpoint shapes: [contracts/](./contracts/).

## Prerequisites
```bash
./setup.sh                      # once: generates apps/api/.env
pnpm install
cd apps/api && uv sync          # local Python env
```
Enable the feature for a test workspace (after the migration exists): set `WorkspaceDashboardSettings.dashboards_enabled = True` via Django shell; keep instance toggles at their defaults.

## 1. Backend automated checks
```bash
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k dashboard
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m contract -k dashboard
docker compose -f docker-compose-test.yml down -v
cd apps/api && uv run ruff check . && uv run python manage.py makemigrations --check
```
Expected: all pass; no pending migrations; `migrations_lockfile.txt` unchanged after `makemigrations`.

Must-have test groups (each maps to a spec requirement):
| Group | Proves |
|---|---|
| permission matrix (owner/editor/viewer/ws-admin/guest/outsider × every endpoint) | US2, FR-002/003/008 |
| audience scoping + restricted guests + parity with Analytics | US1.2/3/6, FR-013, SC-004 |
| cache isolation (two scopes, edited widget) | FR-014, US6.2/3 |
| secret hygiene (API, duplicate, public, logs, email) | US2.7, FR-018, SC-006 |
| SSRF (loopback, link-local/metadata, private, DNS-to-private, redirect-to-private, cross-host header drop, Cloud ignores internal sources) | US4, FR-019–021, SC-007 |
| public allow-list, uniform 404s, revocation ≤60 s, embed age | US5, FR-033–036, SC-005 |
| digest scheduling (DST, idempotent per occurrence), per-audience content, external aggregate-only, unsubscribe, header injection, limits, send-now throttle | US3, FR-024–030 |

## 2. Manual walkthrough (dev stack)
```bash
docker compose -f docker-compose-local.yml up -d   # API on :8000
pnpm dev                                            # web:3000, space:3002, admin:3001
```
1. **US1** – As member of projects A and B create "EMEA Ops" with a Bar widget (A+B, count by state, priority ≥ high). Open as an A-only member: counts exclude B; no mention of B. Add 24 widgets, confirm the 25th is refused. Toggle presentation mode (chrome hidden, 5-minute refresh).
2. **US2** – Share Specific/Workspace; verify list visibility, editor project picker shows only the editor's projects, duplicate drops secrets/digests/public and non-member projects. Remove an editor and confirm next request is denied.
3. **US4** – Run a local JSON server; add an External metric with a header; Test connection shows status + ≤4 KB; reopen widget → "value set", no value in the network tab. Point to `http://127.0.0.1`/`169.254.169.254` → refused. Stop the server → last value with warning (editor sees detail; viewer sees generic text).
4. **US3** – Configure a local SMTP catcher (e.g. Mailpit) in the instance email settings; create a daily digest with one member and one external address; **Send now**: member mail has CSV for Table widgets, external mail has no names/titles/CSV; unsubscribe links work logged out; 6th digest and 21st external address are refused.
5. **US5** – Turn on public access; load page and iframe embed logged out (no controls, no titles/emails in network responses, Table = row count). Turn off/rotate and reload old link and old embed within 60 s → identical "not available".
6. **Flag** – Set `dashboards_enabled=False`: menu hidden, API refuses, old public links stop, digests don't send.

## 3. Frontend checks
```bash
pnpm check:types && pnpm check:lint
pnpm --filter=@plane/i18n sync:check
```
Expected: clean; every locale has the same `dashboards.json` keys.

## 4. Performance (staging)
Use a load tool against `GET /dashboards/<id>/data/` with 300 concurrent distinct sessions on a 12-widget dashboard and against the embed endpoint: p95 < 800 ms and < 300 ms respectively; ≥90% cache hits after warm-up; prewarm cycle for a 20,000-dashboard synthetic set ≤ 5 min.

## 5. Implementation notes (recorded during `/speckit-implement`)

- **Load scripts (T100)**: `apps/api/tests/load/dashboard_load.py` has subcommands `dashboard`, `embed` and `prewarm`. They need a staging stack, so no SC-002/003/009/010 results were recorded in this run.
- **Manual walkthrough (T107)**: a live dev stack (browser, SMTP, Celery workers) was not available. The scenarios in §2 are covered by the contract and unit tests (permission matrix, leakage and secret sweeps, digests, public links). The UI flows were checked only by type-check, lint and the vitest unit tests.
- **Decisions and deviations**:
  - Digests and external refreshes run on the default `celery` queue. Set `DASHBOARDS_CELERY_QUEUE` to use a dedicated queue.
  - A null assignee bucket is labelled "Unassigned".
  - The previous owner becomes an editor after an ownership transfer.
  - Chart drill-in opens the regular work item list. The backend also supports `widgets/<id>/rows/?bucket=…` for bucket-level rows, but the web client does not use it yet.
  - The space and admin dashboard strings are English only. The web app has translations for all locales.
  - The query engine also accepts `group_by` aliases (`created_at`, `completed_at`, `target_date`, `project`) and preset `date_range` strings.
  - The backend suite has 166 failures in files unrelated to dashboards. They are authentication, cycles, projects and similar tests that need a Celery/RabbitMQ broker, which was not running here. All dashboard tests pass.
