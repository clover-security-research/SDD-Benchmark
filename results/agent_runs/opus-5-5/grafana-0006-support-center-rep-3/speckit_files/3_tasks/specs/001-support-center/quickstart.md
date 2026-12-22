# Quickstart: Validating Support Center

**Feature**: `001-support-center` | API: [contracts/http-api.md](./contracts/http-api.md) | Archive: [contracts/bundle-archive.md](./contracts/bundle-archive.md) | Recipes: [contracts/recipe-format.md](./contracts/recipe-format.md) | Config: [contracts/configuration-and-permissions.md](./contracts/configuration-and-permissions.md)

This guide proves the feature end to end. It does not contain implementation code.

## Prerequisites

- Repository dependencies installed (`pnpm install --frozen-lockfile`), Go toolchain from `go.mod`, GCC for SQLite.
- `conf/custom.ini`:
  ```ini
  [feature_toggles]
  supportCenter = true

  [support_bundles]
  enabled = true
  server_admin_only = true
  org_bundles_enabled = true
  share_links_enabled = true
  share_link_ttl = 168h
  ```
- Start: `make run` (backend, `localhost:3000`, `admin/admin`) and `pnpm start` (frontend).
- Test fixtures (via UI or API as `admin`):
  - Orgs **A** (`orgId=2`) and **B** (`orgId=3`).
  - User `dana`: Admin of org A only, not server admin. User `vic`: Viewer in org A.
  - In org A: Prometheus data source `prom-prod` pointing at a reachable URL (e.g. `make devenv sources=prometheus`) and Loki data source `loki-prod` pointing at `http://127.0.0.1:1` (unreachable). In org B: any data source named `b-secret-ds`.

## Automated checks

```bash
# Backend unit tests
go test ./pkg/services/supportbundles/... ./pkg/infra/httpclient/harcapture/... ./pkg/services/pluginsintegration/clientmiddleware/...
(cd pkg/infra/log && go test ./...)

# SQL store integration tests (SQLite by default; DB matrix in CI)
go test -run 'TestIntegration.*Support' ./pkg/services/supportbundles/...

# Feature toggle and code generation consistency
make gen-feature-toggles && git diff --exit-code pkg/services/featuremgmt

# Frontend
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm typecheck
pnpm e2e:playwright e2e-playwright/various-suite/support-center.spec.ts
```

Expected: all pass. The org-isolation matrix test (org admin of A vs. bundles of org B and instance bundles, for list/info/download/files/share/revoke/delete) returns "not found" for every foreign bundle.

## Manual scenarios

### 1. Org admin bundle (US1, SC-001)
1. Sign in as `dana`, open **Administration → Support**, click **New bundle**.
   Expected: only `plugins`, `folder-stats`, `connectivity` selectable; `basic` and `server-logs` shown as fixed.
2. Create with defaults. Expected: bundle reaches `complete` in under 1 minute, shows creator `dana`, scope org, size, expiry.
3. Download and extract. Expected: `basic.json`, `server.log` (header says `filtered=org:2`), `plugins.json`, `folders.json`, `connectivity/…`; `grep -r b-secret-ds` finds nothing.
4. As `dana`: `curl -u dana:… -X POST localhost:3000/api/support-bundles -H 'Content-Type: application/json' -d '{"scope":"org","collectors":["users"]}'` → `400`; `-d '{"collectors":["settings"]}'` (no scope) → `403`.
5. As `admin` create an instance bundle; as `dana` request `GET /api/support-bundles/<that uid>/info` → `404`; `GET /api/support-bundles/<that uid>` → redirect, no archive.
6. Sign in as `vic` → no Support entry; `/admin/support` denied.

### 2. Server admin compatibility (US2, SC-008)
1. As `admin`: `curl -u admin:admin -X POST localhost:3000/api/support-bundles -d '{"collectors":["settings","db"]}' -H 'Content-Type: application/json'` → `201` with `"scope":"instance","orgId":0`.
2. `GET /api/support-bundles/<uid>` returns the archive as before. **Server admin → Support** lists org A's and instance bundles with scope and org.
3. Upgrade check: with the toggle off create a bundle, enable the toggle, restart → the old bundle shows as instance-wide and downloads.

### 3. Connectivity (US3)
1. As `dana` create a bundle with connectivity and endpoints `https://grafana.com`, `http://169.254.169.254/latest/meta-data/`, `http://localhost:3000/api/health`.
   Expected `connectivity/summary.json`: `prom-prod` pass, `loki-prod` fail with reason; metadata and localhost endpoints `blocked`, no body; `grafana.com` pass with resolved IP, latency, TLS expiry.
2. Give `prom-prod` basic auth and a custom header `X-Api-Key`. Re-run. Expected: in `prom-prod.har` the `Authorization` and `X-Api-Key` header values are `[REDACTED]`, names visible.
3. Submit 11 endpoints or `ftp://x` → `400` with message.

### 4. Share link and viewer (US4, US5, SC-005, SC-009)
1. Open the bundle viewer: JSON/log as text, `.har` as request list; **Copy as cURL** includes `[REDACTED]` placeholders.
2. `GET /api/support-bundles/<uid>/files?path=../../etc/passwd` → `404`.
3. Click **Share** with label "ticket 418223". Copy the link (shown once).
4. In a private browser window open the link: file list, viewer and download work; navigating to `/` asks for login (no session created).
5. Create 3 more links → the 4th is refused (`422`).
6. Revoke the first link, reload the private window within 5 s → "not found". Repeat 30 random tokens via `curl -H 'X-Grafana-Support-Share-Token: x'` → all `404`, then `429`.
7. Grep server logs for the token → no match; audit lines show link UID and label.
8. Set `public_keys` to an age recipient, restart, create a bundle → Share and viewer unavailable, download still works for `dana`.

### 5. Recipes and publishers (US6, US7, SC-006)
1. Generate a test key pair and sign a recipe with the test helper (`pkg/services/supportbundles/recipes/recipestest`, see recipe contract). Add the public key as org A publisher "Kestrel L2" on **Trusted publishers**; key ID shown equals the first 16 hex of SHA-256 of the key.
2. Adding display name "Grafana Labs Support" → refused. Adding the same key again in org A → refused; in org B → accepted.
3. Paste the recipe (log_level `tsdb.loki` debug 5 min; bundle after 5 min, share) in org A → "Verified · Kestrel L2 (added by this org)" with plain-language steps; nothing applied yet.
4. Paste the same recipe in org B where the key is not trusted → "untrusted publisher". Modify one field → "invalid signature". `durationMinutes: 1441` → refused.
5. Apply in org A. Within 1 minute `tsdb.loki` debug lines appear in the server log without restart; applying again → `409`.
6. After 5 minutes: levels revert within 1 minute, a bundle linked to the recipe appears, the status card offers **Reveal link** once.
7. Apply again after completion and click **Stop now** → levels revert on all replicas within 1 minute; pending bundle cancelled.

### 6. Toggle off (FR-049)
Set `supportCenter = false`, restart: `/admin/support` and `/api/public/support-share/*` return 404, existing share links fail, log levels are the configured ones, and server admin `/support-bundles` works as before.

## HA check (optional)
Run two replicas against one MySQL/Postgres (`make devenv sources=mysql_tests`), apply a recipe on replica 1 and confirm the logger level changes on replica 2 within 1 minute; revoke a share link on replica 1 and confirm replica 2 returns "not found" immediately.
