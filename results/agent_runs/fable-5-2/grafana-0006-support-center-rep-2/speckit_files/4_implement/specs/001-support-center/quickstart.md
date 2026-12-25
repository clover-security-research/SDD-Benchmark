# Quickstart: validating Support Center

How to run the feature locally and prove each user story works. Interfaces are in
[contracts/](./contracts/), entities in [data-model.md](./data-model.md).

## Prerequisites

- Node and Go at the versions pinned in `.nvmrc` and `go.mod`; GCC for SQLite.
- `pnpm install --frozen-lockfile`
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  supportCenter = true

  [support_bundles]
  enabled = true
  ```

## Run

```bash
make run        # backend on localhost:3000, admin/admin
pnpm start      # frontend dev server
```

Test data used below:

1. As `admin`, create a second org ("Org B") and two users: `dana` (Admin of the main org, "Org A")
   and `bea` (Admin of Org B). Add an Editor `ed` to Org A.
2. In Org A add two core data sources: a Prometheus pointing at a reachable address with basic
   auth (`make devenv sources=prometheus` provides one) and a Loki pointing at a closed port. Add
   a custom header marked secret to one of them.
3. In Org B add one data source of any type.

## Automated checks

```bash
# Backend unit tests for the feature
go test ./pkg/services/supportbundles/... ./pkg/infra/log/... ./pkg/infra/httpclient/...

# Store tests against the database matrix
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres
make test-go-integration   # includes TestIntegrationSupport* on SQLite

# Frontend
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm typecheck && pnpm lint

# Generated files are current
make gen-feature-toggles && make gen-go && make i18n-extract && git diff --exit-code
```

Expected: all pass; no diff after generation.

## Scenario 1: org-scoped bundles (User Story 1)

1. Sign in as `dana`, open **Administration → Support**, click **New bundle**. The picker lists
   only plugin information, folder statistics and connectivity. Create with defaults.
2. The bundle reaches **complete**. The list shows state, creator, size, expiry and share status.
3. Download it. It holds `manifest.json`, `basic.json`, `plugins.json`, folder statistics and
   `connectivity/…`; no `settings.json`, no `server.log`. `plugins.json` mentions Org A only.
4. Bypass the picker:

   ```bash
   curl -u dana:… -X POST localhost:3000/api/support/bundles \
     -H 'Content-Type: application/json' -d '{"collectors":["settings"]}'
   ```

   Expected: `400`, message names the collector.
5. As `bea`, with the UID from step 2, request
   `GET /api/support/bundles/<uid>`, `…/download`, `…/files?name=basic.json`, `…/links`,
   `DELETE …`, and the legacy `GET /api/support-bundles/<uid>`. Expected: each answers exactly as
   for a made-up UID.
6. As `dana`, `GET /api/support-bundles` (legacy list). Expected: refused; no instance-wide list.
7. As `ed`, open `/support`. Expected: access denied.
8. As `admin`, open **Server admin → Support**, create a bundle with the existing request
   (`{"collectors":["basic","settings"]}`). Expected: works as before; the response also has
   `orgId: 0` and `scope: "instance"`.
9. Restart with the toggle off, create a bundle as `admin`, restart with it on. Expected: that
   bundle is listed as instance-wide and `dana` cannot reach it.

## Scenario 2: connectivity check (User Story 2)

1. As `dana`, create a bundle with connectivity and extra endpoint
   `https://grafana.com/api/health`.
2. `connectivity/summary.json` has one row per data source and one for the endpoint: Prometheus
   `pass`, Loki `fail` with a reason, each with status, DNS, address, latency, certificate expiry
   where applicable.
3. Search the unpacked bundle for the basic-auth password and the secret header value:

   ```bash
   grep -R "<the password>" bundle/ ; grep -R "<the header value>" bundle/
   ```

   Expected: no match. The Prometheus record shows `Authorization: *********` and a `masked` entry
   of kind `basic`.
4. Create bundles with these extra endpoints, one at a time: `http://127.0.0.1:3000/api/health`,
   `http://169.254.169.254/latest/meta-data/`, and a public URL that redirects to
   `http://localhost:3000/`. Expected: each row says `blocked by policy`, with no status, body or
   exchange record; the redirect case records the first hop only.
5. Submit 11 extra endpoints, then `ftp://example.com`. Expected: `400` each, naming the problem.
6. Submit `datasourceUIDs` containing the Org B data source UID. Expected: `400`.
7. While a bundle builds, run queries against the Prometheus data source from Explore. Expected:
   its record holds only the health-check requests.
8. Add an extra endpoint that never answers (for example a firewalled address). Expected: the row
   fails after about 15 seconds and the bundle still completes.

## Scenario 3: viewer (User Story 3)

1. Open a complete bundle. Text files show as text; `*.har` as a request list with a detail pane;
   the summary as a table.
2. Point an extra endpoint at a page returning `<script>alert(1)</script>` and view the recorded
   body. Expected: the markup is shown as characters; nothing runs.
3. Open `/api/support/bundles/<uid>/files?name=<that har>` directly in the browser. Expected:
   plain text or a download, with `nosniff` and the sandbox policy headers.
4. Request `…/files?name=../../etc/passwd` and `…/files?name=nope.txt`. Expected: `404`.
5. Set `public_keys` to an `age` recipient, restart, create a bundle. Expected: no View action,
   file routes answer `404`, download gives `.tar.gz.age`.

## Scenario 4: share links (User Story 4)

1. On a complete bundle click **Share**, add a label. A notice says what the bundle can contain and
   invites a review. The link is shown once; reopening the dialog shows label, created, expiry,
   download count and last download only.
2. Open the link in a private window. Expected: file list, viewer, Copy as cURL and Download work
   with no session. The network panel shows the token only in a request header, never in a URL.
3. `grep gsb_ data/log/grafana.log`. Expected: no match.
4. Create links until the fourth. Expected: refused with an explanation.
5. Revoke a link, reload the private window. Expected: at once, the same response as for
   `#gsb_` followed by random characters.
6. Set `share_link_lifetime = 1m`, restart, create a link, download twice, wait past one minute.
   Expected: the link stops working; downloads did not extend it.
7. Delete a shared bundle. Expected: its link stops working at once.
8. With an active long-lived link, confirm (unit test with a fake clock, or by shortening
   retention in a test build) that cleanup keeps the bundle past 72 hours and removes it after the
   link ends.
9. Send more than the rate limit of requests with invalid tokens from one address. Expected: `429`.
10. Set `share_links_enabled = false`, restart. Expected: existing links answer `404`; Share is not
    offered.

## Scenario 5: server log (User Story 5)

1. As `admin`, create an instance-wide bundle. `server.log` starts with the header line naming the
   replica and holds up to 2,000 lines.
2. As `dana`, create an org bundle. Expected: no `server.log`; the page says the log is in
   instance-wide bundles.
3. Set `org_admin_instance_diagnostics = true`, restart, repeat step 2. Expected: `server.log`
   present.
4. Cause log lines with secrets (for example a failed data source request whose URL carries
   `?token=abc123`). Expected: the value is `*********` in `server.log`.

## Scenario 6: recipes (User Story 6)

1. Generate an Ed25519 key pair and sign a recipe as described in
   [contracts/recipe-format.md](./contracts/recipe-format.md) (the backend test helpers include a
   signer). Register the public key:

   ```ini
   [support_bundles.publisher.test]
   name = Test Support
   public_key = <base64>
   ```

2. As `admin`, **Server admin → Support → Recipes**, paste a recipe with a `logging` step
   (`tsdb.prometheus`, `debug`, 2 minutes) and a `bundle` step (delay 1 minute, `share: true`).
   Expected: "Verified", "Test Support", type "instance", steps in plain language, and a notice
   about the sign-in-free link.
3. **Apply**. Expected: debug lines from `tsdb.prometheus` appear within about 10 seconds; the
   status card counts down.
4. After 1 minute a bundle appears; the card offers **Share**; the link is shown once.
5. After 2 minutes debug lines stop. Repeat and press **Stop now**; repeat and restart the
   server. Expected: the level is back each time.
6. Refusals, each with nothing changed: one byte of the payload altered; `expiresAt` in the past;
   key not registered; `durationMinutes: 1441`; a step `{"type":"profile"}`; 21 steps; an extra
   unknown field.
7. Apply the same recipe twice. Expected: second is refused until the first ends.
8. As `dana` on a default instance, apply the logging recipe. Expected: refused, "ask a server
   admin". With `org_admin_instance_diagnostics = true`: accepted.
9. As `dana`, apply a recipe naming the `settings` collector. Expected: refused before anything
   changes.
10. As `bea`, request `dana`'s run by UID and try to stop it. Expected: not found.
11. HA: run two backends on one PostgreSQL database (`make devenv sources=postgres`), apply on one.
    Expected: both log at debug within about 10 seconds; stop the applying backend and the other
    still restores at the end time.

## Scenario 7: org publishers (User Story 7)

1. As `dana`, **Trusted publishers → Add**, name "Kestrel L2", a second test key. A recipe signed
   with it verifies in Org A, labelled "added by this organization".
2. As `bea`, verify the same recipe. Expected: unknown publisher. Add the same key in Org B.
   Expected: accepted there; each org sees only its own entry plus the read-only built-in and
   instance ones.
3. As `dana`, add a publisher named "Test Support", then "Test  Supp0rt", then one using the
   instance publisher's key. Expected: all refused.
4. Sign a logging recipe with the Kestrel key and apply it in Org A. Expected: refused, logging
   needs an instance-trusted publisher. An endpoint + bundle recipe from the same key is accepted.

## Switch-off checks

- Turn the toggle off (restart): `/support`, `/api/support/…`, `/api/admin/support/…` and every
  share link answer 404; the existing pages and API behave as before; active logging changes are
  gone.
- `[support_bundles] enabled = false`: nothing in the feature responds.
