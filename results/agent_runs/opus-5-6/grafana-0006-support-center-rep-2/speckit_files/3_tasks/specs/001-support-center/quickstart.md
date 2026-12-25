# Quickstart: validating Support Center

Scenarios that show the feature works end to end. Request and response details are in [contracts/rest-api.md](./contracts/rest-api.md); limits are in [data-model.md](./data-model.md).

## Prerequisites

- Go and Node versions from `go.mod` and `.nvmrc`; GCC for SQLite.
- `pnpm install --frozen-lockfile`
- In `conf/custom.ini`:

```ini
[feature_toggles]
supportCenter = true

[support_bundles]
enabled = true
server_admin_only = true
```

- Start with `make run` and `pnpm start`, then open `http://localhost:3000` (admin/admin).
- Create org A and org B, and a user `dana` who is Admin in A only. Add one working and one failing HTTP data source to org A.

## Automated checks

```bash
# Backend
go test ./pkg/services/supportbundles/... ./pkg/infra/httpclient/... ./pkg/middleware/...
(cd pkg/infra/log && go test -race ./...)
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden
go test ./pkg/services/featuremgmt/...

# Limits and exactly-once behaviour on every database
make devenv sources=postgres_tests,mysql_tests
go test -run TestIntegration ./pkg/services/supportbundles/...
make test-go-integration-postgres
make test-go-integration-mysql

# Frontend
pnpm exec jest --no-watch public/app/features/support-bundles public/app/core/navtree
pnpm typecheck && pnpm lint
pnpm e2e:playwright e2e-playwright/various-suite/support-center.spec.ts
pnpm e2e:playwright e2e-playwright/unauthenticated/support-share.spec.ts
```

## Scenario 1: org bundle and isolation (US1)

1. As `dana`, open **Administration → Support**, choose **New bundle** and keep the defaults.
2. Expect it to complete in under a minute and to appear first, with state, creator, size, expiry and share status.
3. Download it. Expect the files in [contracts/bundle-files.md](./contracts/bundle-files.md), no `settings.json`, and nothing from org B in `plugins.json`, `folders.json` or `server.log`.
4. As the server admin in org B, create an org-scoped bundle. As `dana`, request it by identifier with each by-identifier route.
5. Expect the same status and body as for an invented identifier.
6. As `dana`, `POST` with `{"collectors": ["settings"]}`. Expect 400 and no new bundle.
7. As an Editor in org A, open the page and call the API. Expect access denied.

## Scenario 2: connectivity (US2)

1. Give data sources unique secrets using basic auth, a bearer token, a custom header and SigV4.
2. Create a bundle with an extra endpoint that redirects twice.
3. Expect a summary row for each, a recording of the failing exchange, and three recorded hops.
4. Extract the archive and search for each secret, raw and in base64. Expect no match, and `*********` where each was sent.
5. Create a bundle with `http://127.0.0.1:3000/metrics`, `http://169.254.169.254/` and a public address that redirects to either.
6. Expect `blocked`, no details, and no request received at the destination.
7. Submit 11 endpoints, then a `file://` URL. Expect 400 naming the problem.

## Scenario 3: viewer (US3)

1. Point an endpoint check at a page containing `<script>`. Open the recording. Expect plain text, with nothing run or loaded.
2. Open the file's API address directly. Expect plain text.
3. Record a request whose URL contains `'; touch /tmp/owned; '`. Use **Copy as cURL** and paste into `bash`. Expect one `curl` process and no `/tmp/owned`.
4. Set `public_keys`, restart, and create a bundle. Expect only **Download**, with an explanation.

## Scenario 4: share link (US4)

1. Create a link and open it in a private window. Expect to view files and download, with no route into the rest of Grafana.
2. Revoke it and reload. Expect the same response as for an invented token.
3. Create links until one is refused. Expect three.
4. Search the server log, a new bundle and `/metrics` for the token. Expect no match.
5. With browser telemetry configured, open the link and watch the network panel. Expect no telemetry requests.

## Scenario 5: recipes and publishers (US5, US6)

1. Create a test Ed25519 key with the test helper in `recipes/recipestest`. Add it to `recipe_publisher_keys` and restart.
2. As `dana`, paste a recipe that sets `tsdb.loki` to `debug` for 2 minutes and creates a shared bundle after 1 minute.
3. Expect the publisher and all steps, with the note that the whole server is affected, before **Apply** is available.
4. Apply it. Expect a link shown once, debug lines within 60 seconds, and a countdown.
5. Restart Grafana before the bundle is due. Expect one bundle, and the log level back at its configured value.
6. Change one character of the document. Expect `invalid_signature`.
7. Remove the key from the configuration and add it in org A instead. Expect the recipe to be refused because it changes a log level. A recipe without that step shows **Verified**, marked as added by this org, and is not trusted in org B.

## Scenario 6: several replicas (US5)

1. Run two servers on one PostgreSQL database with different `instance_name` values and ports.
2. Apply a log-level recipe on one. Expect debug output on both within 60 seconds.
3. Choose **Stop now** on the other. Expect both to return within 60 seconds.
4. Apply again, then stop the database. Expect both to return to configured levels at the end time.
5. Apply a delayed bundle step. Expect exactly one bundle.

## Scenario 7: compatibility (US7)

1. With the toggle off, create a bundle. Turn the toggle on and restart.
2. Expect the bundle on the server page as instance-wide, and not visible to `dana`.
3. Run an existing script unchanged as server admin: create with only `collectors`, list, download, delete. Expect success.
4. Open `/support-bundles`. Expect the server page without the deprecation notice.
5. Turn the toggle off again. Expect today's page and routes, and that a link made earlier no longer works.
