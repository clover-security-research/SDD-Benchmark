# Quickstart: validating Support Center

How to prove the feature works from end to end. This guide covers setup and checks only. Schemas are in
[contracts/](./contracts/), and entities and states are in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions as pinned in `go.mod` and `.nvmrc`. `pnpm install --frozen-lockfile`.
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  supportCenter = true

  [support_bundles]
  connectivity_private_allow_list = 10.255.255.1/32   ; lets org bundles probe the unreachable test host
  recipe_poll_interval = 5s
  ; recipe_publishers = Test Instance Key=<base64 raw key from step 6.1>
  ```

- `make run` (backend, localhost:3000, admin/admin) and `pnpm start` (frontend).
- Test data: create org **A** and org **B**. In each, create a user who is an org **Admin** but not a server admin
  (`dana-a`, `dana-b`). In org A add a working Prometheus data source (`make devenv sources=prometheus`) and one data
  source pointing at an unreachable host (`http://10.255.255.1:9090`).

## Automated checks

```bash
# backend
go test ./pkg/services/supportbundles/... ./pkg/infra/httpclient/httpclientprovider/...
(cd pkg/infra/log && go test ./...)
go test -run 'TestIntegrationSupport' ./pkg/services/supportbundles/...
go test -run TestMigrations ./pkg/services/sqlstore/migrations/
make lint-go

# frontend
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/various-suite/support-center.spec.ts
```

Expected: every test passes. The authorization matrix test and the redaction corpus test are the release gates for
SC-005 and SC-007.

## Manual scenarios

### 1. Org bundle (US1)

1. Sign in as `dana-a` → **Administration → Support** → **New bundle**.
   **Expect**: only `plugins`, `folder-stats` and `connectivity` can be picked (preselected). The form says *Basic
   information* and *Server log excerpt* are always included.
2. Submit with the defaults. Wait for `complete`.
   **Expect**: the row shows scope *Organization*, creator, size, expiry and collectors.
3. Copy the bundle UID. Sign in as `dana-b` (org B) and call
   `curl -u dana-b:pw localhost:3000/api/support-bundles/<uid>/info`.
   **Expect**: `404 support-bundles.not-found`, the same body as for a random UID. Repeat for `/files`, `/shares`
   (POST), `DELETE`, and the legacy `GET /<uid>` (expect a `302` to `/support-bundles`, the same as for a random UID).
4. As `dana-a`, `POST /api/support-bundles` with body `{"collectors":["settings"]}`.
   **Expect**: `400 support-bundles.collector-scope`.
5. As `dana-a`, `POST /api/support-bundles` with body `{"collectors":["plugins"]}` (old shape).
   **Expect**: `201`, and the response has `"scope":"org","orgId":<A>`.

### 2. Connectivity (US2)

1. Create a bundle in org A with endpoints `https://grafana.com` and `http://10.255.255.1/` (allow-listed in the
   prerequisites; without the allow list it would show `blocked`).
   **Expect**: `connectivity/summary.json` lists both data sources and both endpoints. The unreachable data source and
   endpoint show `timeout` after about 15s. The bundle still completes.
2. Open **View** → `connectivity/datasources/<uid>.har`.
   **Expect**: the request list and detail pane show the TLS chain and the body as plain text. Header values for
   `Authorization` read `*********`.
3. Click **Copy as cURL**.
   **Expect**: the command has `<REDACTED:Authorization>`.
4. Enter endpoints `http://127.0.0.1:3000`, `http://169.254.169.254/latest/meta-data`, `ftp://x` and 11 URLs.
   **Expect**: the form refuses each one with the rule named (`endpoint-forbidden-address`, `endpoint-scheme`,
   `endpoint-limit`).
5. Endpoint `http://127.0.0.1.nip.io:3000` (resolves to loopback).
   **Expect**: the form accepts it (hostname). The summary then shows `blocked` and the HAR entry has
   `_blocked: "blocked by policy: loopback"`. No request reaches port 3000 (check the Grafana access log).
6. Redaction corpus: run `go test -run TestConnectivityRedactionCorpus ./pkg/services/supportbundles/connectivity/`.
   **Expect**: it passes. The test greps the whole archive for each secret.

### 3. Server admin regression (US3)

1. Before enabling the toggle, as `admin`, create a bundle and save its download URL.
2. Enable the toggle and restart.
   **Expect**: the old bundle is listed with scope *Instance* on **Server admin → Support**, and the saved URL still
   downloads it.
3. `POST /api/support-bundles {"collectors":["settings","db"]}` as `admin` → `201`, `scope: instance`.
4. As `dana-a`, open `/admin/server/support` and call `POST /api/support-bundles?scope=instance`.
   **Expect**: access refused (`403`).

### 4. Share links (US4)

1. On the org A bundle, click **Share** with label `ticket 418223`.
   **Expect**: a URL `…/support-share#gsb_…` is shown once, with a warning.
2. Open it in a private window.
   **Expect**: the file list, the viewer and the download all work. There is no Grafana chrome and no navigation.
   DevTools shows `Referrer-Policy: no-referrer` and `Cache-Control: no-store`. The request URLs do not contain the
   token.
3. `grep gsb_ data/log/grafana.log` and check the bundle's `server.log`.
   **Expect**: no matches.
4. Create 3 more links.
   **Expect**: the 4th is refused with `share-limit`.
5. **Revoke** the first link and reload the private window.
   **Expect**: "This link is no longer available".
6. Expiry: `go test -run TestShareLinkFixedExpiry ./pkg/services/supportbundles/...` (synctest: a download on day 6
   does not extend the link, and the link is refused on day 7).
7. Delete the bundle.
   **Expect**: every remaining link returns `unavailable`.
8. Set `share_links_enabled = false` and restart.
   **Expect**: no **Share** button, and existing links return `unavailable`.
9. Hammer `GET /api/support-share` with random tokens (`for i in $(seq 40); do curl -s -o /dev/null -w '%{http_code}\n' -H 'X-Grafana-Support-Share-Token: gsb_x' localhost:3000/api/support-share; done`).
   **Expect**: `404`s, then `429`s.

### 5. Viewer (US5)

1. Create an endpoint that returns `<script>alert(1)</script>` (for example a local `python3 -m http.server` serving
   that file on an allow-listed host, using an instance bundle as `admin`).
   **Expect**: the HAR detail pane shows the literal text. No alert runs.
2. Set `public_keys` to an age recipient and create a bundle.
   **Expect**: the viewer says encrypted bundles can only be downloaded, and the share page offers download only.

### 6. Recipes (US6, US7)

1. Generate a test key pair and sign a recipe:
   `go run ./pkg/services/supportbundles/recipes/recipesign -gen-key > /tmp/k.json`, then
   `go run ./pkg/services/supportbundles/recipes/recipesign -key /tmp/k.json -in recipe.json > signed.json`.
   Put the public key in `recipe_publishers` and restart.
2. `recipe.json`: one step `logLevel tsdb.prometheus debug 2 min`, plus `bundle waitMinutes 2, collectors [connectivity], share true`.
   As `admin` on **Server admin → Support → Recipes**, paste `signed.json`.
   **Expect**: *Verified · Test Instance Key*, type *instance*, and plain-language steps that mention the server-wide
   log level change and the share link.
3. **Apply** → confirm.
   **Expect**: debug lines from `logger=tsdb.prometheus` appear in the console at once, with no restart. The status card
   counts down.
4. After 2 minutes.
   **Expect**: debug lines stop, a bundle with `recipeRunUid` exists, and the status card shows the share URL to
   `admin` only.
5. Apply again while active → `409 recipe_already_active` and the status card is shown.
6. Change one character of `title` in `signed.json` → `recipe_signature_invalid`. Set `expiresAt` in the past and
   re-sign → `recipe_expired`. Use `durationMinutes: 1441` → `recipe_log_level_duration` (step 0).
7. **Stop now** on a fresh run → the levels revert at once.
8. Restart semantics: apply, stop Grafana, start Grafana. **Expect**: after one poll interval the run is `stopped`
   (reason *server restarted*) and the levels are at their configured values. The HA variant is covered by
   `TestOverrideReconcileHA` (two reconcilers sharing one SQLite DB, with synctest).
9. Org publisher: as `dana-a`, add the public key of a second key pair on **Trusted publishers** with the name
   `Kestrel L2`.
   **Expect**: the key ID shown is 16 hex chars. A recipe with only `endpoint` and `bundle` steps verifies in org A, is
   refused in org B with `recipe_untrusted_key`, and a version with a `logLevel` step is refused with
   `recipe_log_level_org_publisher`.
10. As `dana-a`, try to add the instance key from step 1 → `publisher_key_reserved`.

### 7. Toggle off (FR-047)

Set `supportCenter = false` and restart.
**Expect**: `/admin/support` returns 404, `/api/support-share` returns 404, the collector list matches the pre-feature
list (no `connectivity` or `server-log`), and `GET /api/support-bundles` as `admin` returns the same payload shape as
before (plus nothing new beyond the optional fields).

### 8. Metrics and usage stats

`curl localhost:3000/metrics | grep -E 'grafana_support_bundle_(build_duration_seconds|share_downloads_total)'` shows
both. `GET /api/admin/usage-report-preview` (as admin) contains the `stats.support_bundles.*` keys.
