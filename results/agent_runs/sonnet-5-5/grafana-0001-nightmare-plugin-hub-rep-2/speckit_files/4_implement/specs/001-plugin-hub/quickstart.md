# Quickstart: Validating Plugin Hub

## Prerequisites
- Enterprise/licensed dev build; `pluginHub = true` under `[feature_toggles]` in `conf/custom.ini`
- `[plugin_hub]` configured with an account artifact store (a local HTTPS test server is acceptable for dev)
- Run with `make run` (backend) and `pnpm start` (frontend); log in as `admin/admin`
- Three users: author (`submit`), curator (`curate`), installer (`install`). Grant the actions per [contracts/hub-api.md](./contracts/hub-api.md).

## Automated checks
```bash
go test ./pkg/plugins/manager/signature/... ./pkg/services/pluginhub/...
make test-go-integration                 # DB-backed stores (TestIntegration*)
pnpm exec jest --no-watch public/app/features/plugins/admin
make gen-feature-toggles && make gen-go  # must leave no diff
```

## Scenario walk-through
1. **Submit/approve (US1)**: Sign a sample plugin with an account key, submit as author, confirm status `submitted` and that it is not installable. Approve as the same user and expect a denial. Approve as the curator and expect `approved`.
2. **Rejections (US1/US3)**: Submit unsigned, wrong-key, modified-file and level-mismatch builds. Each must be rejected with a reason.
3. **Install (US2)**: Install the approved plugin and confirm it loads. Point an entry at a non-permitted host, at `127.0.0.1` and at a redirecting host, and confirm refusal with nothing stored.
4. **Tamper (US2/US3)**: Install an archive with an extra file or a `../` path and confirm no partial install is left. Load a plugin with an unsigned ID on an "internal" list and confirm it is still rejected.
5. **Template (US4)**: Install with a template and confirm the datasource works. Then grep API responses, logs and audit output for the secret value (expect 0 hits).
6. **Fleet (US5)**: With two stacks (one opted in) approve a plugin and confirm that only the opted-in stack installs it. Check that a second account sees nothing.
7. **Update/pin (US6)**: Approve v1.1 (installed on an unpinned stack, updates) and v2.0 (not auto-installed). A pinned stack stays put.
8. **Toggle off (US8/SC-011)**: Set `pluginHub=false`, confirm Hub routes return 404 and the existing plugin test suites pass unchanged.
