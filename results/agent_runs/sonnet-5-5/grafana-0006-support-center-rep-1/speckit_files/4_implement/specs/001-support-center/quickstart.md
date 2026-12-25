# Quickstart: Validating Support Center

## Prerequisites
- Go and Node per `go.mod` / `.nvmrc`; `pnpm install --frozen-lockfile`.
- Config (`conf/custom.ini`):
  ```ini
  [feature_toggles]
  supportCenter = true
  [support_bundles]
  server_admin_only = false
  ```
- Run: `make run` and `pnpm start` (login `admin`/`admin`). Create org B and a non-server-admin org Admin user for org A.

## Automated checks
```bash
go test ./pkg/infra/log/ ./pkg/services/supportbundles/...
make test-go-integration            # SQL-backed store, migrations (TestIntegration*)
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm e2e:playwright e2e-playwright/support-center/   # US1–US3 flow
make gen-feature-toggles && make lint-go && pnpm lint && pnpm typecheck
```

## Scenarios
1. **Org bundle (US1)**: as org-A admin open *Administration → Support*, create default bundle; expect state `complete`, only org collectors listed, `orgId`/`scope:"org"`. `curl` the bundle UID with an org-B admin → 404. Legacy `POST {"collectors":[...]}` as server admin → response includes `orgId:0, scope:"instance"`.
2. **Connectivity + log (US2)**: add a failing data source and extra endpoint; download and confirm `connectivity/*.har`, `summary.json` (fail row), `server-log.txt`; add `http://169.254.169.254/` as org admin → refused entry in summary; a header `Authorization` in HAR shows `*********`.
3. **Share (US3)**: Share → copy link once; open in a private window (`/support/shared/<token>`), view HAR, Copy as cURL, download. Revoke → next request returns the same 404 as a random token. A 4th link → refused. Confirm expiry = creation + 7 d regardless of downloads (unit test with `synctest`).
4. **Recipe (US4/5)**: sign a recipe with a test key (`go test` helper `recipes/testkeys`), add the key under *Trusted publishers* in org A; verify shows "Verified · <name>"; apply as org admin with only bundle step; apply a `log_level` recipe as org admin → refused; as server admin → level changes, `GET /api/health`-visible debug lines within 1 minute on all replicas (run two instances against one DB), reverts on expiry or *Stop now*.
5. **Regression (US6)**: with `server_admin_only=true` an org admin gets 403 on `/admin/support`; with `org_bundles_enabled=false` org page unavailable.

## Expected outcomes
All scenarios match the acceptance scenarios in [spec.md](./spec.md); API shapes match [contracts/http-api.md](./contracts/http-api.md) and [contracts/recipe-format.md](./contracts/recipe-format.md).
