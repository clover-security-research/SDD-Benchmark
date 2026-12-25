# Quickstart: validating Support Center

Scenarios that prove the feature works end to end. Formats and status codes are in [contracts/](contracts/), tables in [data-model.md](data-model.md).

## Setup

`conf/custom.ini`:

```ini
[feature_toggles]
supportCenter = true

[log]
level = info

[support_bundles]
recipe_publisher_keys = Test Support:<base64 public key>
```

```bash
make run        # backend, localhost:3000, admin/admin
pnpm start      # frontend
```

Create orgs A and B, users `dana` (Admin in A and B), `omar` (Admin in B only) and `vera` (Viewer in A). `admin` is Sam, the server admin. In org A add a TestData data source, a working and a broken Graphite data source with basic auth password `s3cr3t-canary-A`, and, if its plugin is installed, one separate-process data source such as Loki (it is not bundled with a development build). A data source whose plugin is missing is reported as `not_run`. Add a folder and a data source in org B named `ORG-B-CANARY`.

Generate a test signing key and sign documents as described in [recipe.md](contracts/recipe.md#signature). The Go tests include a signing helper; no signing tool ships with the product.

## Automated checks

```bash
go test ./pkg/services/supportbundles/... ./pkg/infra/httpclient/harcapture/... ./pkg/middleware/...
(cd pkg/infra/log && go test -race ./...)
# fails until a person has regenerated the golden file (T009)
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden
make devenv sources=postgres_tests,mysql_tests
make test-go-integration-postgres && make test-go-integration-mysql
pnpm exec jest --no-watch public/app/features/support-bundles public/app/core/navtree
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/various-suite/support-center.spec.ts
```

## Scenarios

### 1. Org bundle and isolation (US1; SC-001, SC-006)

1. As `dana` in org A, open **Administration → Support**, choose **New bundle**, keep defaults and create.
   *Expect*: only org collectors offered; complete in under a minute; download works.
2. Extract it and run `grep -r ORG-B-CANARY .`
   *Expect*: no match.
3. As `omar`, use the bundle's UID for download, files, share and delete; repeat with a random UID.
   *Expect*: identical responses for both; not in the list.
4. As `dana`, `POST /api/support-bundles` with `{"collectors":["settings"]}` and then `{"collectors":[],"scope":"instance"}`.
   *Expect*: 403, and no new bundle.
5. As `vera`, open the page and call the API. *Expect*: denied.

### 2. Upgrade and compatibility (US2; SC-011)

1. With the toggle off, create a bundle as `admin`. Turn the toggle on and restart.
   *Expect*: `admin` sees it as instance-wide and can download it; `dana` does not see it.
2. `curl -u admin:admin -H 'Content-Type: application/json' -d '{"collectors":["basic","settings"]}' localhost:3000/api/support-bundles`
   *Expect*: 201 with `"scope":"instance"`; `/support-bundles` leads to the server page.
3. Turn the toggle off and restart. *Expect*: old page and access; every new route, including shared links, returns 404.

### 3. Connectivity and masking (US3; SC-007)

1. Create a bundle with a public endpoint, `http://127.0.0.1:3000`, `http://169.254.169.254/` and a public name resolving to a private address.
   *Expect*: the first is recorded with redirects; the others say only "blocked by server policy", and no request reaches them.
2. Search the extracted bundle for `s3cr3t-canary-A` in plain, base64 and URL-encoded form.
   *Expect*: no match. Header names remain, with masked values.
3. Read `summary.json`. *Expect*: Graphite `recorded`; Loki has a health result and, until its SDK supports recording, `not_recorded`.
4. Allow the private host in configuration, restart and repeat. *Expect*: allowed; loopback is still blocked.

### 4. Log excerpt (US3)

Generate activity in both orgs and create one org and one instance-wide bundle.
*Expect*: every line of the org log is valid JSON with org A's ID, and the metadata notes the omission. The instance log includes both orgs and entries without one.

### 5. Share link (US4; SC-008)

1. Create a link and open it in a private window. *Expect*: files and download work; there is no navigation; nothing else is reachable.
2. Revoke it and reload. Compare the response with that for a made-up token. *Expect*: identical.
3. Send 10 simultaneous create requests. *Expect*: exactly 3 active links.
4. With `router_logging = true` and tracing on, search server logs, spans and `/metrics` for the token.
   *Expect*: no match. The browser sends no analytics, and no other site receives the token.
   Chromium ignores `Referrer-Policy` for fonts and images loaded from styles: it sends the page URL to Grafana itself, where the request log masks it, and only the origin to other hosts.
5. Set `share_links_enabled = false` and restart. *Expect*: existing links fail.

### 6. Viewer (US5)

Serve a response body containing `<script>alert(1)</script>` from a Graphite data source whose URL contains `';touch$IFS/tmp/pwned;'` (header values are masked, so they cannot carry the text). Open the recording, copy as cURL and paste it into a shell.
*Expect*: shown as text; nothing runs; `/tmp/pwned` does not exist. Opening the file URL directly also shows text.

### 7. Recipe (US6; SC-005, SC-009)

1. Paste a recipe signed by `Test Support` with `tsdb.testdata` at debug for 4 minutes and a bundle after 4 minutes.
   *Expect*: publisher, source of trust and steps shown; nothing changes before **Apply**.
2. Apply and query TestData. *Expect*: debug lines without restart; levels back within a minute of the end; one bundle, started 150 s before the levels end, with the debug lines in its log.
   With less than about 3 minutes of logging the bundle starts at once and contains few or no debug lines.
3. Change one character, let it expire, use an unknown key, add an unknown step. *Expect*: each refused; levels unchanged.
4. Apply again and restart the server. *Expect*: configured level in force; the scheduled bundle is still created once.
5. As `omar`, stop the run by ID. *Expect*: 404. As `admin`: it stops.

### 8. Publishers (US7)

As `dana`, add a second key in org A. *Expect*: its recipes verify in A but not in B or on the server page; its log-level steps are refused with an explanation. Adding the same key in B succeeds. The name "Grafana  Labs Suppоrt" (with a Cyrillic "о") is refused.

### 9. Two replicas (FR-055)

Run two servers on one Postgres or MySQL database.
*Expect*: revocation applies at once on both; levels change on both within 15 s; a scheduled bundle is created once; stopping the database does not extend an override; killing the replica that is building marks the bundle failed within about 2 minutes, or by the next poll after that.
