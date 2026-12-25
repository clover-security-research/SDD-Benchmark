# Quickstart: Support Center Validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide runs the feature end to end on a local Grafana. It is a validation guide: it lists scenarios, commands and expected outcomes. Behaviour is defined in the spec and the contracts, and implementation detail belongs in `tasks.md`.

## Prerequisites

- Repository set up as in `AGENTS.md`: `pnpm install --frozen-lockfile`, Go toolchain from `go.mod`, GCC for SQLite.
- Feature toggle on for local runs. Add to `conf/custom.ini`:

  ```ini
  [feature_toggles]
  enable = supportCenter

  [support_bundles]
  server_log_lines = 2000
  connectivity_max_endpoints = 10
  share_link_ttl = 168h
  ```

- Two test users in a non-default org: `dana` (Org Admin in org B) and `sam` (Editor in org B). Plus the default `admin` (Grafana Admin).
- A data source with a working health check, and a second one that is unreachable.
- Optional, for database coverage: `make devenv sources=postgres_tests,mysql_tests`.

## 1. Start the services

```bash
make run          # backend with hot reload at http://localhost:3000 (admin/admin)
pnpm start        # frontend dev server
```

Expected: Grafana starts with no errors about `supportCenter`, and `/admin/support` is reachable for `dana`.

## 2. Org admin creates an org bundle (US1)

1. Sign in as `dana`. Open **Administration → Support**.
2. Create a bundle with default collectors.
3. Expected: the bundle reaches `complete`, appears only in org B, with state, creator, size, expiry and share status.
4. Sign in as `sam` (Editor). Open the same page.
5. Expected: no create or share controls; the page shows no bundles created by other orgs.

API check (replace `$DANA_TOKEN`):

```bash
curl -s -H "Authorization: Bearer $DANA_TOKEN" -H "Content-Type: application/json" \
  -d '{"scope":"organization","collectors":[]}' http://localhost:3000/api/support-bundles
curl -s -H "Authorization: Bearer $DANA_TOKEN" http://localhost:3000/api/support-bundles
```

Expected: `201` with `scope: "organization"` and `organizationId` of org B; the list returns only org B bundles, newest first.

Scope check: the same `dana` request with `"scope":"instance"` returns `403` while `server_admin_only = true`.

## 3. Connectivity check and extra endpoints (US3)

1. Create a bundle with the connectivity collector, one reachable URL and one unreachable URL (for example a closed local port).
2. Expected: one HAR file per data source, one `endpoints.har`, and a `summary` table with pass or fail per item, status code, DNS result, address, latency and TLS expiry.
3. Open a request in the viewer and use **Copy as cURL**. Expected: the `Authorization` header and `Cookie` values are `*********`, and the request shape is otherwise unchanged.
4. Submit an 11th URL, or a `file://` URL. Expected: refused with a clear message before the bundle is created.
5. Use a URL that does not respond. Expected: recorded as failed with a timeout reason after 15 seconds; the other results are still produced.

Unit check: `go test ./pkg/services/supportbundles/connectivity/... -run Test -v` (synctest cases cover the 15-second timeout and the 10-redirect limit).

## 4. Server log excerpt (US4)

1. Write known lines to the log, for example by sending requests that log at the current level.
2. Create a bundle and open `server-logs.txt` in the viewer.
3. Expected: the excerpt ends with those lines and has at most `server_log_lines` lines. `basic.json` names the replica (`replica`).

## 5. Share links (US2)

1. In a complete unencrypted bundle, create a share link with label `Ticket 1234`.
2. Expected: the URL is shown once, in the form `https://<grafana>/support/shared/<token>`, with a 43-character token. The row shows label, creation time, expiry, and download count `0`.
3. Open the link in a signed-out browser session. Expected: file list, file viewing and download work. The download count becomes `1`; the expiry does not change.
4. Revoke the link. Expected: the next access, with no delay, returns `404 not found or expired`.
5. Create three links, then try a fourth. Expected: refused with a message naming the three-link limit.
6. Delete the bundle. Expected: its links stop working.
7. Limit check: set the clock or the `expires_at` to past 7 days and access the link. Expected: refused.

Automated: `go test ./pkg/services/supportbundles/share/... ./pkg/services/supportbundles/supportbundlesimpl/... -run TestIntegration -v` covers the limit race, the unique token hash and expiry at 7 days.

## 6. Recipes: debug logging for a few minutes (US5)

Create a test publisher key pair. Keep the private key out of the repo. Publish the public key in config for the test:

```ini
[support_bundles]
recipe_publisher_keys = <base64 of the 32-byte test public key>
```

1. Sign a recipe body from [contracts/recipe-format.md](./contracts/recipe-format.md) with the test private key. Include a `log_level` step for `tsdb.prometheus` at `debug` for 5 minutes, and a `bundle` step with `afterMinutes: 2` and `share: true`.
2. Paste it on the Recipes page. Expected: each step in plain language and the label `Verified · <publisher display name>`.
3. Apply it. Expected: the card shows a countdown for the log level step, and `tsdb.prometheus` logs at debug.
4. Wait 5 minutes, or press **Stop now** at any time. Expected: the level returns to its configured value within 1 minute (SC-006) without restart, and Stop is idempotent (press again: no error, same state).
5. After 2 minutes, expected: a bundle is created in org B with the listed collectors plus always-included ones, and a share link appears on the status card.
6. Negative cases, each must be refused with nothing applied:
   - edit one character of the body: bad signature;
   - a `keyId` that matches no publisher: unknown publisher;
   - `expiresAt` in the past: expired;
   - `minutes: 1441`: refused;
   - an unknown logger name: refused with the name shown;
   - the same recipe pasted again in org B: the existing run is shown, no second run (FR-034).
7. Publisher scope: `dana` adds a publisher in org B and signs a recipe with it: verified in org B. Another org does not verify it (US6 independent test).

Automated: `go test ./pkg/services/supportbundles/recipe/... -run Test -v` (signature, canonical form test vector, step validation). `synctest` covers the 240-minute restore and the 1,440-minute limit.

## 7. Multi-replica behaviour (SC-006)

With two Grafana processes sharing one database (for example, two instances on different ports against Postgres):

1. Apply a recipe through replica A.
2. Expected: replica B reports the same level within one reconciler tick (15 s), and both revert within 1 minute of the end time.
3. Restart replica B during an active override. Expected: B starts at its configured level; A keeps the override until it ends (research R-06).

## 8. Existing behaviour unchanged (US7, SC-009)

1. As `admin`, open **Server admin → Support**. Expected: instance-wide bundle, all collectors offered, always-included server log present.
2. Call the legacy endpoint with only collectors:

   ```bash
   curl -s -u admin:admin -H "Content-Type: application/json" \
     -d '{"collectors":["settings"]}' http://localhost:3000/api/support-bundles
   ```

   Expected: `201`, with `scope: "instance"` and `organizationId: 0` added.
3. Bundles from before the upgrade (no `organizationId`) appear as instance-wide with no change to their download links.

## 9. Redaction (SC-008)

Create a bundle with a data source whose settings contain a password and a secret header. Extract the archive and search it:

```bash
tar -xzf <uid>.tar.gz -C /tmp/bundle-check
grep -R -i -E "password|secret|authorization|cookie|token" /tmp/bundle-check | grep -v '\*\*\*\*\*\*\*\*\*' | head
```

Expected: no credential value is unmasked. Matches that remain are key names, not values. Use a fresh empty directory for extraction.

## 10. Encrypted bundles (FR-016)

Set `public_keys` to an age X25519 recipient, create a bundle, and open it.

Expected: download is offered; the viewer, file list, share creation and share page are not offered (`409` from the API).

## 11. Feature toggle off

Remove `supportCenter` from `[feature_toggles] enable`, restart.

Expected: the new routes return 404; `/support-bundles` works as before; the legacy endpoint behaves exactly as in section 8.

## 12. Test commands

```bash
# Backend, targeted
go test -run TestSupportBundle ./pkg/services/supportbundles/...
go test -run TestIntegration ./pkg/services/supportbundles/... ./pkg/services/sqlstore/migrations/...
make test-go-integration-postgres      # after make devenv sources=postgres_tests
make lint-go

# Frontend
pnpm test public/app/features/support-bundles
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm typecheck
pnpm lint
pnpm e2e:playwright e2e/support-center/*.spec.ts   # path to be set by the frontend PR

# Generated code
make gen-feature-toggles
make gen-go
```

## Expected outcome

Every numbered section passes. The spec's Success Criteria are covered as follows: SC-001 and SC-004 by sections 2 and 5; SC-002 by the share flow timing; SC-003 by section 4; SC-005 by sections 5 and 7; SC-006 by section 7; SC-007 by section 6 negatives; SC-008 by section 9; SC-009 by section 8; SC-010 is measured after the public preview and is not part of local validation.
