# Quickstart: Validating Support Center

## Prerequisites
- Enable toggle: `[feature_toggles] supportCenter = true` in `conf/custom.ini`; `[support_bundles] server_admin_only = false` is not required (org bundles use `org_bundles_enabled`).
- Backend: `make run` (admin/admin); frontend: `pnpm start`.
- Two orgs, an org admin in org A (no Grafana Admin), one Prometheus-type and one testdata data source in each org.

## Automated
```bash
go test ./pkg/services/supportbundles/... ./pkg/infra/log/...
go test -run TestIntegration ./pkg/services/supportbundles/... ./pkg/services/sqlstore/migrations/...
pnpm exec jest --no-watch public/app/features/support-bundles
pnpm e2e:playwright e2e-playwright/support-bundles/*.spec.ts
```

## Scenario 1 — Org bundle (US1, SC-001/002/008)
1. As org-A admin, `POST /api/support-bundles` with `{"collectors":[],"connectivity":{"endpoints":["https://example.com"]}}`; expect 201 with `orgId`, `scope:"org"`.
2. Poll list until `complete`; download. Expect basic info, log excerpt, one HAR per org-A data source, `connectivity/summary.json`; no org-B data, no auth headers (see [data-model.md](./data-model.md)).
3. Legacy request `{"collectors":["basic"]}` still returns 201.
4. Request an org-B bundle UID ⇒ denied.

## Scenario 2 — Outbound guard (FR-010)
Add endpoint `http://169.254.169.254/` ⇒ summary row `fail` with "destination not allowed"; no request leaves the server.

## Scenario 3 — Viewer (US2)
Open a bundle in Administration → Support; view JSON, log, a HAR entry and the summary table; Copy as cURL shows `<REDACTED…>` placeholders.

## Scenario 4 — Share (US3, SC-006)
Share ⇒ link shown once; open in a private window, list/view/download; revoke ⇒ same URL returns "link not available". Create 4th link ⇒ refused. With synctest-based test, verify hard expiry at 7 d and bundle retention while a link is active.

## Scenario 5 — Recipe (US4/US5, SC-007)
Register a test publisher key (org admin), sign a recipe with `log_level` ⇒ refused in the org (requires server admin); a recipe with only `endpoint`/`bundle` steps verifies and applies. As server admin apply a recipe signed by an instance key: `logger=` goes to debug within 10 s on all replicas (run two instances against one DB), reverts at expiry or on Stop now.

## Scenario 6 — Regression (US6, SC-009)
Run the existing `supportbundlesimpl` tests unchanged; as a non-admin confirm Server admin → Support is hidden by default.

Contract details: [contracts/http-api.md](./contracts/http-api.md).
