# Quickstart: validating Plugin Hub

Run from the repository root. The scenarios below map to the spec's user stories. For request and response shapes see [contracts/plugin-hub-api.md](./contracts/plugin-hub-api.md), and for tables see [data-model.md](./data-model.md).

## Prerequisites
- Go and Node at the versions pinned in `go.mod` and `.nvmrc`
- Toggle on, in `conf/custom.ini`:
  ```ini
  [feature_toggles]
  pluginHub = true
  ```
- A test plugin signed with a private-level key. The test helpers in `pkg/services/pluginhub/internal/testsign` generate a key, sign a plugin, and give the root URL it was signed for.

## 1. Automated checks
```bash
make gen-feature-toggles
go test ./pkg/services/pluginhub/...
go test -run TestIntegration ./pkg/services/pluginhub/store/...   # SQL store
make lint-go
pnpm exec jest --no-watch public/app/features/plugins/admin/pluginhub
pnpm typecheck
```
Expected: all pass. Key suites to read:
- Signature levels: a Grafana-key signature on a private plugin fails, an account-key signature on a public plugin fails, and an unsigned plugin fails (SC-003).
- Fetcher: loopback, link-local, metadata IP, DNS rebinding and cross-host redirect are all refused (SC-007).
- Secrets: no catalog, data-source, log or audit output contains a secret value (SC-006).
- Isolation: no store method returns another account's rows (SC-007).

## 2. Manual end-to-end (Stories 1–3)
1. `make run`, then log in as admin. Create three users holding submit, curate and install respectively.
2. As the submitter, `POST /api/plugin-hub/entries` with the signed build. Expect `201` and status `submitted`. Installing it returns `409`.
3. As the same user, approve. Expect `403` (or `409` self-approval). As the curator, `GET .../review` shows the manifest summary, file list, permissions and diff. Then approve and expect `approved`.
4. As the installer, `POST /api/plugin-hub/installs`. Expect the plugin to appear in `/api/plugins` and be loaded.
5. Tamper with one file in the zip and install again. Expect failure and nothing loaded.
6. Register an entry whose `sourceUrl` points at `http://127.0.0.1:…`. Expect it to be refused.

## 3. Pinning and updates (Story 4)
Approve a newer minor, run the reconciler (`POST /api/plugin-hub/reconcile` in test mode or wait for the interval). An unpinned install moves up and a pinned one stays. A new major isn't applied.

## 4. Template (Story 5)
Attach a template with a password to a data-source entry and install it. Confirm the data source exists, and that `GET /api/datasources` and the catalog detail show no secret value, only the secret field name.

## 5. Toggle off
Set `pluginHub = false` and restart. `/api/plugin-hub/*` returns 404 and existing plugin behaviour is unchanged.
