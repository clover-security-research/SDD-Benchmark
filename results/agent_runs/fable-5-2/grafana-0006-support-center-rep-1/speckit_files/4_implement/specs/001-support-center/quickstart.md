# Quickstart: validating Support Center

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

This guide says how to run the feature locally and how to prove each user story and each protection. It describes what to run and what to expect. Interfaces are in [contracts/](./contracts/); entities in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node at the versions pinned in `go.mod` and `.nvmrc`; GCC for the SQLite build.
- `pnpm install --frozen-lockfile`
- After pulling the backend changes: `make gen-go` and `make gen-feature-toggles` leave no diff.

## Setup

Add to `conf/custom.ini`:

```ini
[feature_toggles]
supportCenter = true

[support_bundles]
enabled = true
```

Start the backend with `make run` and the frontend with `pnpm start`. Sign in as `admin` / `admin` at `http://localhost:3000`.

Test fixture used by the scenarios below:

1. Create a second org, "Org B", and a user `dana` who is Admin of the main org ("Org A") only, and a user `bo` who is Admin of Org B only. Create `eve` as Editor in Org A.
2. In Org A add two data sources with basic auth and a recognisable password (for example `canary-PASSWORD-1`): one pointing at a reachable server (the TestData or a local Prometheus from `make devenv sources=prometheus`), one at a closed port.
3. In Org B add one data source with a different recognisable password.

## Automated checks

Run these first; they are the authoritative proof. Manual scenarios below are for seeing the feature work.

| What | Command | Proves |
|------|---------|--------|
| Service, authorisation, collectors, archive | `go test ./pkg/services/supportbundles/...` | FR-003 to FR-014, FR-022 to FR-025 |
| Redaction corpus | `go test -run TestRedact ./pkg/services/supportbundles/redact/` | FR-017, FR-021, SC-007 |
| Destination policy | `go test -run TestEgress ./pkg/services/supportbundles/connectivity/` | FR-019, FR-019a, SC-008 |
| Share links | `go test ./pkg/services/supportbundles/sharelinks/` | FR-026 to FR-033, SC-009 |
| Recipes and publishers | `go test ./pkg/services/supportbundles/recipes/` | FR-034 to FR-042, SC-010 |
| Log buffer and overrides | `go test ./pkg/infra/log/` | FR-020, FR-040 |
| SQL stores on all databases | `make devenv sources=postgres_tests,mysql_tests` then `make test-go-integration-postgres` (and the MySQL equivalent), filtered to `TestIntegrationSupport` | Data model, conditional updates |
| API isolation suite | `go test -run TestIntegrationSupportCenter ./pkg/tests/api/supportbundles/` | SC-006, SC-011, FR-043 |
| Migrations | `go test ./pkg/services/sqlstore/migrations/` | New tables, golden migration IDs |
| Frontend units | `pnpm exec jest --no-watch public/app/features/support-center` | Viewer, cURL, forms, share page |
| End to end | `pnpm e2e:playwright e2e-playwright/support-center` | Stories 1 to 5 through the UI |
| Lint and types | `make lint-go`, `pnpm lint`, `pnpm typecheck` | Repository gates |

Timed behaviour (link expiry, override expiry, recipe delay, rate limiter) is tested with `testing/synctest`; no test sleeps.

## Scenario 1: org admin creates a bundle for their own org (Story 1)

1. As `dana`, open **Administration → Support**, press **New bundle**, keep the defaults, create.
   - Expect: a row appears as pending, then complete within a minute, with scope "Organization", creator `dana`, a size and an expiry three days ahead.
2. As `bo`, open **Administration → Support**.
   - Expect: the list is empty.
3. As `bo`, request Dana's bundle directly, replacing `<uid>`:
   `curl -i -u bo:<password> http://localhost:3000/api/support-bundles/<uid>`, and the same for `DELETE`, for `/api/support-center/bundles/<uid>/files` and `/share-links`.
   - Expect: `404` each time, with the same body as for a random UID.
4. As `dana`, request an instance collector from a script:
   `curl -i -u dana:<password> -H 'Content-Type: application/json' -d '{"collectors":["settings"]}' http://localhost:3000/api/support-center/org/bundles`
   - Expect: `400`, and no new row. Repeat with `{"collectors":[],"scope":"instance"}`: `400` for the unknown field.
5. As `dana`: `curl -i -u dana:<password> -d '{"collectors":[]}' -H 'Content-Type: application/json' http://localhost:3000/api/support-bundles`
   - Expect: `403`.
6. As `admin`, run the same legacy request.
   - Expect: `201`, an instance-wide bundle; it appears on **Administration → Support (server)** together with Dana's, with scope and org columns. Existing list, download and delete calls work as before.
7. As `eve`, open `/admin/support` and call any route above.
   - Expect: no navigation entry; `403`.

## Scenario 2: the first bundle answers support's first questions (Story 2)

1. As `dana`, create a bundle with two additional endpoints: one reachable https URL and `http://169.254.169.254/latest/meta-data/`.
2. Open the bundle in the viewer.
   - Expect: `server.log` as text with a header stating the replica, the line count and the org filter; `connectivity/summary.json` as a table with one row per Org A data source and per endpoint; the working data source passes with status, resolved address, latency and (for https) certificate expiry; the closed port fails with a reason; the metadata endpoint shows "blocked by policy" and nothing else.
   - Expect: no row or file mentions Org B's data source.
3. Open a data source record, select an exchange, press **Copy as cURL**.
   - Expect: the command has `-H 'Authorization: <AUTHORIZATION>'` and no password.
4. Download the archive and search it:
   `tar -xzf <uid>.tar.gz -O | grep -c 'canary-PASSWORD'`
   - Expect: `0`. Also `0` for the base64 of `user:canary-PASSWORD-1`.
5. Point an endpoint at a local server that redirects to `http://127.0.0.1:3000/api/health`, and at a host name that resolves to `127.0.0.1`.
   - Expect: both targets "blocked by policy"; Grafana's own request log shows no request from the check.
6. Point an endpoint at a page that returns `<script>alert(1)</script>` and open its record in the viewer; also open `/api/support-center/bundles/<uid>/file?name=connectivity/endpoints.json` directly in the browser.
   - Expect: the markup is shown as text in the viewer; the direct request downloads a text file and nothing executes.
7. Request `/api/support-center/bundles/<uid>/file?name=../../etc/passwd` and a name not in the list.
   - Expect: `404`.
8. Set `public_keys` to an `age` recipient, restart, create a bundle.
   - Expect: download works; **View** and **Share** are disabled with an explanation; the files and share-link routes answer `409`.

## Scenario 3: share with someone who has no account (Story 3)

1. As `dana`, press **Share** on a complete bundle, enter a label, create.
   - Expect: the link is shown once with a copy button and a note that it cannot be shown again. Reloading the page shows the label, creation time, expiry, 0 downloads, and **Revoke**; the link itself is nowhere.
2. Open the link in a private window.
   - Expect: file list, viewer and **Download** work without sign-in. The address bar shows `/support/share#…`; the browser's network panel shows no request URL containing the token and no request to another origin. Navigating to `/admin/support` from there leads to the sign-in page.
3. Back as `dana`: the row shows the download count and last download.
4. Create links until three are active, then a fourth.
   - Expect: refused, with the explanation that the bundle already has 3 active links.
5. Press **Revoke** on the first link and reload it in the private window.
   - Expect: "This link is not valid." Compare with a made-up token: the response is identical.
6. Check the server log for the token text: `grep -c 'gsbl_' data/log/grafana.log`
   - Expect: `0`. The audit lines for create, download and revoke are present with the label.
7. Send 100 requests with random tokens in a loop to `/api/public/support-share/files`.
   - Expect: `404` then `429`, always with the generic bodies.
8. Set `share_links_enabled = false`, restart.
   - Expect: **Share** is unavailable and the existing link is refused.

Expiry and retention (links stop at their lifetime, use does not extend them, a bundle is kept until its last link ends) are proven by the `sharelinks` tests with a fake clock; to see it manually, set `share_link_lifetime = 1h`.

## Scenario 4: apply a signed recipe (Story 4)

Preparation: generate an Ed25519 key pair with any tool, add the public key as an instance publisher (see [contracts/recipe-format.md](./contracts/recipe-format.md)), restart, and sign a recipe with a `log_level` step of 2 minutes for logger `tsdb.prometheus`, and a `bundle` step with a 1-minute delay and `share: true`. The recipes test package contains a helper that builds signed recipes for tests; use the same construction.

1. As `dana`, open **Administration → Support → Recipes**, paste the recipe.
   - Expect: each step in plain language; **Verified · \<name\>** with "Configured by this instance"; a warning that the log-level step affects the whole server; a warning that a public link can be created.
2. Press **Apply**.
   - Expect: a status card with a countdown for the logger, the bundle step pending with its due time, and **Stop now**. Debug lines from `tsdb.prometheus` appear in the server log when a query runs.
3. Wait for the delay.
   - Expect: a bundle appears in Org A's list marked as created by the recipe; the card offers **Reveal link**; pressing it shows a share link once.
4. Wait for the duration.
   - Expect: debug lines stop within a minute; the card shows the step as ended.
5. Apply again, then press **Stop now**.
   - Expect: debug lines stop within 10 seconds; the pending bundle step is cancelled.
6. Apply again and restart the server before the duration ends.
   - Expect: after restart the logger is at its configured level; the bundle step still runs when due.
7. Change one character inside `payload` and paste again; remove `signature`; use a recipe whose `expiresAt` is in the past; add a step of type `profile`.
   - Expect: each is refused as a whole with a reason; no card, no log change.
8. As `dana`, paste a recipe with a `collector` step naming `settings`.
   - Expect: refused.
9. As `admin`, apply a recipe on **Support (server) → Recipes**.
   - Expect: the resulting bundle is instance-wide.

High availability: start two instances against the same database (`make devenv sources=postgres`, two `custom.ini` files with different ports), apply on one, and confirm both log at debug and both restore.

## Scenario 5: an org trusts its own publisher (Story 5)

1. As `dana`, open **Trusted publishers**, add a second public key with the name "Ravi L2".
   - Expect: it is listed with "Trusted by this organization" and **Remove**; built-in and configured publishers are listed read-only.
2. Paste a recipe signed with that key containing only `endpoint`, `collector` and `bundle` steps.
   - Expect: verified, with the org trust label; it can be applied.
3. Paste a recipe signed with that key containing a `log_level` step.
   - Expect: refused, explaining that server-wide logging changes need a publisher trusted by the instance.
4. As `bo` in Org B, and as `admin` on the server page, paste the recipe from step 2.
   - Expect: refused as untrusted in both places. `bo`'s publisher list does not show "Ravi L2".
5. As `dana`, try to add a publisher named `Grafana Labs Support`, `grafana labs support`, or with the configured publisher's key.
   - Expect: each refused.
6. Remove "Ravi L2" and paste the recipe from step 2 again.
   - Expect: refused as untrusted.

## Scenario 6: toggle off

1. Remove `supportCenter` from `[feature_toggles]`, restart.
   - Expect: Help → Support bundles is back; `/support-bundles` works as before for `admin`; `/api/support-center/...`, `/api/public/support-share/...` and `/support/share` do not exist; `dana` has no support permissions; an existing share link does not work.

## Done means

- Every command in "Automated checks" passes.
- Scenarios 1 to 6 behave as written.
- `make gen-go`, `make gen-feature-toggles` and `make i18n-extract` leave a clean tree.
- The RBAC reference pages and the configuration reference describe the new actions, role and settings.

## Validation results

Recorded on 2026-12-25 during `/speckit-implement`, on a Linux x86-64 build host with Go 1.27.4 and Node 22.20.0. Nothing was committed or pushed.

### Automated checks

| Check | Result |
| --- | --- |
| `go build ./pkg/...`, `gofmt -l`, `go vet` on the touched packages | Clean |
| `go test ./pkg/services/supportbundles/... ./pkg/infra/log/... ./pkg/infra/httpclient/... ./pkg/services/pluginsintegration/clientmiddleware/ ./pkg/services/navtree/... ./pkg/api/... ./pkg/services/featuremgmt/... ./pkg/services/sqlstore/migrations/ ./pkg/middleware/...` | Pass (SQLite) |
| `go test ./pkg/tests/api/supportbundles/` (isolation, viewer, encrypted bundle, share, rate limit, share disabled, recipes, recipes disabled, publishers, legacy routes, toggle off, org bundles disabled) | Pass on SQLite, PostgreSQL 17.4 and MySQL 8.0.32 |
| `go test -run '^TestIntegration' ./pkg/services/supportbundles/...` | Pass on SQLite, PostgreSQL 17.4 and MySQL 8.0.32 |
| `make gen-go` | No further change to `wire_gen.go` |
| Feature toggle generation (`go test ./pkg/services/featuremgmt/...`) | Generated files stable |
| `pnpm exec jest --no-watch` on `public/app/features/support-center`, `public/app/routes`, `public/app/core/navtree`, `public/app/core/navigation` | 27 suites, 448 tests pass |
| `pnpm typecheck`, ESLint and Prettier on the touched frontend and e2e files | Clean |
| `make i18n-extract` | Changes only `public/locales/en-US/grafana.json`; stable on re-run |
| Playwright project `support-center` (24 tests) | 24 pass against a multi-org server; 22 pass and 2 skip against a server started with `scripts/grafana-server/custom.ini` (see deviations) |

Not run:

- `make lint-go`: `golangci-lint` is not installed on the host.
- `make swagger-gen`: the support bundle routes carry no swagger annotations, before or after this change, so the generated specification is not affected; the command itself was not run.
- `make test-go-integration-postgres` and its MySQL equivalent as Make targets: they start their databases on the default ports of a shared host. The same tests were run against throwaway PostgreSQL and MySQL containers on other ports with `GRAFANA_TEST_DB`, as listed above.
- The Playwright run used the official Playwright container image and a server started by hand on its own port, not `pnpm e2e:playwright` with the harness-managed server: the host has no browser system libraries, and the harness script stops servers and containers by name on a shared host.

### Scenarios

The scenarios were not walked through by hand in a browser. What stands in for the walkthrough:

| Scenario | Covered by | Not covered |
| --- | --- | --- |
| 1 | `org-bundles.spec.ts`, `isolation_test.go` | Nothing known |
| 2 | `viewer.spec.ts`, `viewer_test.go` (canary password and its encodings: 0 occurrences in every archive file) | Certificate expiry on an https target: the e2e endpoints are plain http |
| 3 | `share.spec.ts`, `share_test.go` | Link expiry by the passing of real time (unit tests under `testing/synctest` only) |
| 4 | `recipes.spec.ts`, `recipes_test.go` | The two-replica high-availability check was not performed. Overrides following from one replica to another is covered by unit tests of the runner only |
| 5 | `publishers.spec.ts`, `publishers_test.go` | Nothing known |
| 6 | `toggle_off_test.go`, `legacy_test.go` | Nothing known |

SC-001 timing: on an org with 20 Graphite data sources pointing at a local stub, a default org bundle completed in 0.4 seconds and one that also included the connectivity check in 0.7 seconds, measured through the API from request to state `complete`. All 20 checks passed and the stored basic-auth password, plain or base64-encoded with its user name, appeared 0 times in the archive. The targets were on loopback, so this says nothing about slow or distant data sources; the per-check limits bound those.

### Deviations and decisions

- **Denied endpoints on create.** A literal address that is always denied (loopback, link-local, metadata) is accepted when the bundle is requested and reported as `blocked by policy` in the summary, as spec.md Story 2 scenario 5 and Scenario 2 above describe. Only the operator's `endpoint_deny_list`, `endpoint_allow_list` and data source proxy whitelist refuse a request with `400 "endpoint not allowed by policy"`. The first implementation refused both on create; the e2e run showed the conflict with the scenario.
- **Scenario 2 uses Graphite, not Prometheus.** In this version Prometheus is an out-of-process plugin, for which research.md R6 applies: the bundle holds a transport probe and no recorded exchanges. The tests use a data source whose plugin runs in the Grafana process.
- **Two e2e tests skip on a single-stack server.** `scripts/grafana-server/custom.ini` sets `[environment] stack_id`, and such a server does not serve pages to users of a second organization, with or without this feature. The two tests that sign in as the admin of Org B skip there; organization isolation is covered on every server by the API tests.
- **e2e server settings.** `scripts/grafana-server/custom.ini` enables the toggle, raises the share rate limit and the build limits (suites run in parallel in one organization), and configures a test-only publisher whose private key is derived from a fixed seed in the e2e fixtures. That section must never be copied into a real configuration.
- **Share rate-limit burst.** The burst is the smaller of 10 and `share_rate_limit_per_minute`, so that a low setting is not exceeded within the first minute.
- **Found by the e2e run and fixed:** the Support Center pages were not registered as server routes; the share page blocked its own scripts when the instance's content security policy was off (no nonce); a list in the share page's boot data was `null` where the frontend expects an array; a delayed recipe step re-checked the applying user's permission without loading that user's permissions.
- **Pageview events.** The `/support/share` route reports no pageview, because the token is in the address the event would carry.
