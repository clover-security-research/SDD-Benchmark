# Quickstart: Validating Support Center

Prerequisites: backend and frontend as in `AGENTS.md` (`make run`, `pnpm start`), two orgs (Org 1, Org 2), a non-server-admin Admin in each, and a test Ed25519 key pair for recipe signing. Use a login shell so the pinned Node.js is picked up.

## 0. Enable
```ini
# conf/custom.ini
[feature_toggles]
supportCenter = true
[support_bundles]
server_admin_only = true
org_bundles_enabled = true
trusted_publishers = <testkeyid>:Test Publisher:<base64 pubkey>
```

## 1. Org bundle (US1)
1. Sign in as the Org 1 admin. Open **Administration → Support → New bundle**. Only org collectors appear.
2. Add 2 endpoints and create. Expect `complete` in under 1 min, and it appears first in the list.
3. Open each file in the viewer. The summary should be a table, `connectivity/<ds>` a request list with **Copy as cURL**.
4. Confirm there are no secrets: `grep -ri` for the seeded password/token in the downloaded archive returns nothing.
5. As the Org 2 admin, `GET /api/support-bundles/<uid>` returns 404.

## 2. Sharing (US2)
1. Click **Share**, label it, and copy the URL (shown once).
2. In a private window open `/support/shared/<token>`. Browse and download the archive.
3. Create 3 more links and check the 4th is refused. Revoke one, then reload its URL to see "link unavailable".

## 3. Recipes (US3, US4)
1. Sign a recipe with one `log-level` step (`tsdb.loki`, 2 minutes) using the test key.
2. **Recipes → Verify** shows "Verified · Test Publisher". Apply, then check the debug lines appear in the log excerpt of a new bundle.
3. **Stop now**, then confirm the level is restored. Re-apply a tampered copy and an expired copy, and confirm each is refused.
4. Add the public key as an org publisher in Org 1 and confirm the recipe is refused in Org 2.

## 4. Compatibility (US5)
As server admin, `curl -u admin:admin -XPOST /api/support-bundles -d '{"collectors":["settings"]}'` still returns 201 with `scope:"instance"`. Old download URLs still work.

## 5. Automated checks
```bash
go test ./pkg/infra/log/... ./pkg/services/supportbundles/...
go test -run TestIntegration ./pkg/services/supportbundles/... ./pkg/services/sqlstore/migrations/...
pnpm exec jest --no-watch public/app/features/support-bundles
make gen-feature-toggles && make lint-go && pnpm typecheck
```
Expected: all pass, with two-org isolation, redaction, token-hash and uniform-failure tests included.
