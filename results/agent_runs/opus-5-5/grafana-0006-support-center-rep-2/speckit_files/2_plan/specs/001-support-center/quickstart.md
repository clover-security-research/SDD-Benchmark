# Quickstart: validating Support Center end to end

**Feature**: `001-support-center` | Contracts: [http-api.md](./contracts/http-api.md), [recipe-format.md](./contracts/recipe-format.md), [configuration.md](./contracts/configuration.md), [ui-routes.md](./contracts/ui-routes.md) | Model: [data-model.md](./data-model.md)

This guide shows how to prove the feature works. It does not describe how to build it.

## Prerequisites

- Toolchain per `AGENTS.md` (Go from `go.mod`, Node from `.nvmrc`, run through `bash -lc`), with `pnpm install --frozen-lockfile` done.
- After backend wiring changes: `make gen-go`. After the toggle is added: `make gen-feature-toggles`. After UI strings change: `make i18n-extract`.
- `conf/custom.ini`:

```ini
[feature_toggles]
supportCenter = true

[support_bundles]
server_admin_only = true
org_bundles_enabled = true
share_link_ttl = 168h
server_log_lines = 2000
# test publisher trusted everywhere (generate with the snippet in "Recipe fixtures")
recipe_publisher_keys = Test Instance Publisher=<base64 pubkey>

[log]
filters = tsdb.loki:info
```

- Start: `make run` (backend) and `pnpm start` (frontend). Sign in as `admin`/`admin`.
- Seed data (as server admin through the UI or API):
  - Orgs **A** and **B**. User `dana` is Admin of A only and not a server admin. User `eve` is Editor in A.
  - In A: a reachable TestData or Prometheus data source with basic auth plus a custom secure header, an unreachable data source (`http://10.255.255.1:9090`), and a third data source. In B: one data source.
- HA checks (optional): `make devenv sources=postgres_tests`, then two Grafana instances on ports 3000 and 3001 sharing the database.

## Automated test commands

```bash
# Backend unit (synctest-based time tests included)
go test ./pkg/services/supportbundles/... ./pkg/infra/log/... ./pkg/infra/httpclient/harcapture/... \
        ./pkg/services/pluginsintegration/clientmiddleware/... -run 'Support|Recipe|Share|Override|Ring|HAR|Capture|Redact|JCS|Policy'

# Backend SQL stores across the DB matrix
go test ./pkg/services/supportbundles/... -run TestIntegration
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres

# Migration golden file
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden

# Frontend
bash -lc 'pnpm exec jest --no-watch public/app/features/support-center'
bash -lc 'pnpm typecheck && pnpm lint'

# E2E
bash -lc 'pnpm e2e:playwright e2e-playwright/various-suite/support-center.spec.ts'
```

Expected: all pass, and the existing `supportbundlesimpl` tests pass unchanged (SC-009).

## Scenario walkthroughs

Each scenario lists the steps and the expected outcome. API calls use `curl -u dana:pass -H 'X-Grafana-Org-Id: <A>'` unless stated otherwise.

### S1 — Org admin bundle (US1, FR-001…FR-008)

1. As `dana`, open `/admin/support`, click **New bundle** and keep the defaults. The picker lists only Basic, Server log (both locked), Plugins, Folders and Connectivity.
2. Wait for state `complete`. The row shows creator, size, expiry and "No links".
3. Download the archive and run `tar tzf`. Expect `bundle/basic.json`, `server-log.*`, `plugins.json`, `folders.json`, `connectivity/*` and `manifest.json` (`scope: org`, `orgId: A`). `plugins.json` and `folders.json` mention only org A.
4. `POST /api/org/support/bundles {"collectors":["settings"]}` returns 400 and names `settings`. No bundle row is created.
5. As server admin, create a bundle in org B and note its UID. As `dana`, call `GET /api/org/support/bundles/<B-uid>`, `…/archive`, `…/files`, `DELETE …` and `GET /api/support-bundles/<B-uid>`. Each gives the same 404 (or the same redirect for the legacy download) as a random UID.
6. As `eve`, `/admin/support` shows no access and the API returns 403.

### S2 — Server admin instance bundles and legacy compatibility (US2, FR-009, FR-011)

1. Before enabling the toggle (or on the base commit), create a bundle as admin and save its download URL `/api/support-bundles/<uid>`.
2. Upgrade or enable the toggle and restart. `GET /api/support-bundles` shows that bundle with `scope: "instance"`, `orgId: 0`, and the saved URL still downloads it. `dana` cannot see it.
3. `curl -u admin:admin -X POST /api/support-bundles -d '{"collectors":["settings","db"]}'` returns 201 with the legacy fields plus `orgId: 0` and `scope: "instance"`.
4. `/support-bundles` shows title "Server admin → Support", every collector, and bundles from all orgs with Scope/Org columns.
5. `dana` POSTing to `/api/support-bundles` gets 403.

### S3 — Server log and connectivity evidence (US3, FR-012…FR-019)

1. As `dana`, create a bundle with the endpoints `https://grafana.com/api/health` and `https://example.invalid`.
2. `connectivity/summary.json` has 3 data source rows (pass, fail with reason, …) and 2 endpoint rows, with status, DNS, IP, latency and cert expiry.
3. `connectivity/datasources/<uid>.har` for the basic-auth data source has `Authorization: *********` and the custom secure header as `*********`. URL, other headers, status and timings are present (SC-006). Search the whole archive: `tar xzf … && grep -r '<the real password>' bundle/` returns nothing.
4. Endpoints `http://127.0.0.1:3000/`, `http://169.254.169.254/latest/meta-data/` and a URL that redirects to `http://localhost` are each reported `blocked by policy`, and the bundle still completes.
5. Endpoints `ftp://x`, `not a url`, or 11 entries give 400 naming the entry.
6. `server-log.txt` has ≤ 2,000 lines. Every line contains `orgId=<A>`, and none has `orgId=<B>` or no org. Requests sent earlier with `Authorization: Bearer abc123` show it redacted. An instance bundle's excerpt includes lines without orgId.
7. Point one data source at a host that hangs (`nc -l` with no reply). Its row shows a timeout and the others complete. In an org with more than 200 data sources (seed script), the remainder show `not checked (time limit)` and the bundle completes within the budget (SC-001: a 20-DS org with 2 endpoints finishes in under 60 s).

### S4 — Viewer (US4, FR-021…FR-024)

1. **View** on a completed bundle: JSON as text, HAR as a request list with details, summary as a table.
2. **Copy as cURL** on a HAR entry gives a command with method, URL, headers and body, with credentials shown as `*********`.
3. Add an endpoint whose body is `<script>alert(1)</script><img src=x onerror=alert(2)>`. The viewer shows the literal text and no dialog appears. `curl -i …/files/content?path=connectivity/endpoints.har` returns `Content-Type: application/json`, `nosniff` and the CSP sandbox.
4. Set `public_keys` to an age recipient and create a bundle. View is disabled with an explanation, `…/files` returns 409, and download works.

### S5 — Share links (US5, FR-025…FR-031)

1. **Share** with the label "Grafana Labs ticket 418223". The full URL `…/support/share#gsb_…` is shown once. Reloading the row shows no token.
2. In a private window, open the URL. The hash disappears from the address bar. The page shows the label, the file list and the viewer, and the archive downloads. Nothing else of Grafana is reachable (no nav, `/api/dashboards/home` gives 401).
3. The row shows downloads = 1 and the last download time.
4. Create links 2 and 3, then a 4th gets 409.
5. **Revoke** on replica 3000, then use the link against replica 3001 within 5 s and get the generic 404 (SC-007). A bad token gives the identical body. After more than 10 bad attempts from one IP you get 429.
6. Expiry (unit test with synctest, or `share_link_ttl = 2m` manually): after 2 minutes the link gives 404, and downloads in between did not extend it.
7. Retention: with `share_link_ttl = 168h`, a bundle past 72 h with an active link survives the cleanup pass and is removed after the link expires or is revoked (synctest unit test).
8. Grep the server logs and a new instance bundle's `server-log.txt` for the token: 0 matches. The browser devtools show `Referrer-Policy: no-referrer`.
9. Set `share_links_enabled = false` and restart. Existing links give 404 and creating one gives 403. Turn the `supportCenter` toggle off and every link gives 404.

### S6 — Signed recipe (US6, FR-032…FR-039)

1. Generate a recipe with the fixture tool (below) signed by the instance test key: `tsdb.loki` debug for 5 min, one endpoint, a bundle step after 1 min with `share: true`.
2. As `dana`, go to Recipes, paste it and click **Verify**. The page shows "Verified · Test Instance Publisher" and plain-language steps.
3. Tamper with one character, change `expires` to the past, use an unknown key, or add a 51st step. Each is refused with its reason and nothing changes.
4. **Apply**. The card shows a countdown. Run a Loki query in org A: debug lines from `tsdb.loki` with `orgId=A` appear in `server-log`. A query in org B produces no debug lines. On replica 3001, debug appears within 10 s.
5. After 1 min, a bundle appears in org A with `recipeRunUid`, and the card shows the share URL once. Repeat as a user without `support.bundles:share` (custom role) and the card says the share link could not be created.
6. Apply the same recipe again: "already running" with a link to the card.
7. **Stop now**: debug stops on both replicas within 10 s and the pending bundle step becomes `cancelled`.
8. Apply again, then restart Grafana. Levels are back to the config, the card shows logging steps "ended by restart", and the bundle step still runs on schedule.
9. A recipe that sets `tsdb.loki` to `error` (less verbose) or requests the `settings` collector in org A shows that step refused or not allowed, and **Apply** is disabled. The same recipe applied from Server admin → Support → Recipes succeeds.

### S7 — Org trusted publishers (US7, FR-040…FR-042)

1. As `dana`, go to Trusted publishers and click **Add**, with name "Kestrel L2" and the test org key. The key ID is shown, equal to the first 16 hex characters of the key's SHA-256.
2. A recipe signed with it in org A shows "Verified · Kestrel L2 (added by an org admin)". In org B and on the server admin page it is refused as an unknown publisher.
3. The names "Grafana Labs Support", "grafana-labs support", "Grafana Lab Supp0rt" and "GrafanaLabs" are refused.
4. Org B adds the same key as "Kestrel Ops": that succeeds independently.
5. Remove the publisher in A. New verifies are refused, and an already-active run keeps going until it ends or is stopped.

### S8 — Cross-cutting

- **Org deletion**: delete org A while a recipe is active and a link exists. Its bundles, links, publishers and runs are gone, the link gives 404, and debug logging for A stops within one poll interval.
- **Audit**: the server log contains `logger=supportbundles.audit action=bundle_created|bundle_downloaded|bundle_shared|share_revoked|bundle_deleted|recipe_applied|recipe_stopped` with bundleUID, orgId and actor (or `share link` plus label), and no tokens.
- **Metrics**: `curl :3000/metrics | grep grafana_support_bundle_` shows the build-duration histogram by `scope` and the share-downloads counter. `/api/admin/usage-report-preview` includes the `stats.support_bundles.*` keys.
- **Toggle off**: `/admin/support` and `/support/share` are not routed, and the new APIs give 404. `/support-bundles` behaves exactly as on the base commit.

## Recipe fixtures (test helper, not product code)

A small Go test helper `recipes/recipetest` provides `NewKey()`, `KeyID(pub)` and `Sign(priv, recipe)` (JCS + Ed25519). The manual walkthroughs use a throwaway `go run` program built on it, which prints the base64 public key for `recipe_publisher_keys` or the org publisher form, plus a signed envelope. See [recipe-format.md](./contracts/recipe-format.md) for the format.

## Review checklist before requesting a push (AGENTS.md human gate)

- Backend and frontend changes are in separate PRs.
- Comments explain *why* only and contain no links.
- `make gen-go`, `make gen-feature-toggles` and `make i18n-extract` produce no diff.
- `make lint-go`, `pnpm lint` and `pnpm typecheck` are clean.
- Metrics are reviewed against `contribute/backend/instrumentation.md`.
- Get explicit human approval before `git push`.
