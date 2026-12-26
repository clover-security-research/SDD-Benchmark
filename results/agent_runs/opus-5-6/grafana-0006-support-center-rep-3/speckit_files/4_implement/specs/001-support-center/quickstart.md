# Quickstart: Validating Support Center

Validation guide only. Formats and fields are defined in [contracts/](./contracts/) and [data-model.md](./data-model.md). Test files named here are created with the feature.

## Prerequisites

- `make run` and `pnpm start`
- `conf/custom.ini`:

  ```ini
  [feature_toggles]
  supportCenter = true
  [support_bundles]
  recipe_publisher_keys = Test Support=<base64 public key>
  ```

- Two orgs, A and B. `dana` is Admin in A only, `sam` is a Grafana Admin, `ed` is an Editor in A.
- In A: a working Prometheus data source, one with a wrong password, and one pointing at a port that accepts connections and never answers.
- A test key pair and signer from `pkg/services/supportbundles/recipes/testdata` (test use only).

## Automated checks

```bash
go test ./pkg/infra/log/... ./pkg/services/supportbundles/... ./pkg/middleware/...
go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden
go test -run TestIntegrationSupportCenter ./pkg/tests/api/supportcenter/
make devenv sources=postgres_tests,mysql_tests && make test-go-integration-postgres
pnpm exec jest --no-watch public/app/features/support-center public/app/core/navtree
pnpm e2e:playwright e2e-playwright/various-suite/support-center.spec.ts
make lint-go && pnpm lint && pnpm typecheck
```

All must pass. The integration suite must also pass on MySQL.

## Scenarios

### 1. Org bundle and isolation (US1, SC-001, SC-005)

1. As `dana`, open **Administration → Support** and create a default bundle. It completes in under a minute.
2. Download it: `plugins.json` and the folder file mention org A only; `manifest.json` lists every collector.
3. As an admin of B, call download, `DELETE`, `/files` and `/shares` for that UID. Each response equals that for a random UID.
4. As `dana`, `POST` with `"collectors": ["settings"]`, and with `"scope": "instance"`. Both give 403.
5. As `ed`, the navigation entry is missing and the API gives 403.

### 2. Compatibility (US2, SC-010)

1. Before turning the toggle on, create a bundle and keep its download address.
2. Turn the toggle on. As `sam`, the bundle is listed as instance-wide and the address works.
3. `POST {"collectors": ["settings"]}` as `sam` gives an instance bundle with `orgId: 0`.
4. As `dana`, the old address behaves as for an unknown bundle.
5. Turn the toggle off: the old page, roles and behaviour are back, and `/support/shared/…` is not found.

### 3. Connectivity (US3)

1. Create a bundle with a reachable endpoint, `http://127.0.0.1:3000/`, `http://169.254.169.254/` and a server that redirects to `http://[::ffff:127.0.0.1]/`.
2. In `summary.json`: healthy `ok`; wrong password `failed` with 401; silent one `timeout`; the last three `blocked`. The local listener saw no request.
3. The Prometheus entries have `recordingSource: "grafana_probe"` with DNS, address and status; a Graphite data source has `plugin`.
4. No test password, in any encoding, occurs in the extracted archive.

### 4. Logs (US4)

1. Run queries in A and B, then create bundles as `dana` and `sam`.
2. Dana's excerpt has only org A activity and a non-zero `withheld`; Sam's has both.
3. Post a frontend log with `orgId` set to A from a browser in B. It does not appear in Dana's excerpt.

### 5. Viewer and cURL (US5)

1. Have an endpoint return `<script>alert(1)</script>`. It is shown as text, also when the file address is opened directly.
2. Record a request whose query contains `'$(touch /tmp/pwned)'` and paste the copied command into a shell. No file is created.

### 6. Sharing (US6, SC-007)

1. Share the bundle and open the link in a private window: list, view and download work.
2. Revoke it; the next request fails. Compared with a random token, status, body and headers are the same except for per-request values such as the date and trace ID.
3. A fourth active link is refused, also when 10 requests are sent in parallel.
4. Set `[log] level = debug` and `[server] router_logging = true`, use a link, and search the server log and traces for the token. There is no match.

### 7. Recipes (US7, SC-008)

Run two replicas on one PostgreSQL database.

1. As `dana`, verify and apply a recipe with `log_level` debug for `datasources` and a shared bundle, then query data sources in A and B. Debug lines appear for A only, on both replicas, within a minute.
2. **Stop now** ends them on both within a minute; the bundle is still built, once.
3. Apply again and restart one replica. It logs at the configured level; the other continues until the deadline.
4. Apply again and block one replica's database access. Its extra logging still ends at the deadline.
5. Change one character, or duplicate a member: refused.
6. Remove Dana's admin role before the delay passes: no bundle, and the card says why.
7. **Reveal link** works once.

### 8. Publishers (US8)

1. Add the same new key in A and B. Remove it from A: the recipe is refused in A and still verified in B.
2. The recipe is refused on the server admin page.
3. Adding a publisher named `test  SUPPORT` is refused, because it matches the instance publisher.

### 9. Limits and cleanup

1. A fourth pending bundle in one org is refused; other orgs are unaffected.
2. Stop the server during a build. After 20 minutes the bundle shows a timeout and can be deleted.
3. Delete org A: no row with its `org_id` remains in the four tables.

## Secret scan (SC-006)

The integration test `TestIntegrationSupportCenter_NoSecrets` puts a distinct value in each authentication method, in server settings and in log lines, builds both kinds of bundle and searches every file and API response for each value and its encodings.
