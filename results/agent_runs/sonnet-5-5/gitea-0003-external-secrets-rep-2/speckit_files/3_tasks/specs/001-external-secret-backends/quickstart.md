# Quickstart: validating the feature

Prerequisites: Go toolchain per `docs/build-setup.md`; run from the repo root. Backends are faked with `httptest` in tests; a real Vault dev server (`vault server -dev`) can be used for manual checks.

## 1. Automated checks
```bash
go test -run 'TestExtSecrets' ./services/actions/extsecrets/ ./models/secret/ ./modules/actions/jobparser/
make test-sqlite#TestIntegrationExternalSecrets   # see docs/testing.md for the exact selector
make fmt lint-go lint-templates generate-swagger
```
Expected: path normalization table (traversal, `%2e%2e`, doubled/encoded separators, prefix-boundary), policy deny-by-default, cache keyed per scope and invalidated by `Version`, fork/`pull_request_target` matrix, no value in DB/audit/summary.

## 2. Manual end-to-end
1. Set `[actions] EXTERNAL_SECRETS_ENABLED = true` in `app.ini`; allow the Vault host in `[security] ALLOWED_HOST_LIST`; restart.
2. As an org owner, open Org → Settings → Actions → Secret backends; create a Vault connection (JWT auth) and a grant (`repo`, prefix `apps/myrepo`).
3. Push a workflow using [workflow-syntax.md](contracts/workflow-syntax.md); run it. Expect: masked value in logs, reference row in job summary, nothing new in the `secret` table.
4. Negative: reference an ungranted path; open a fork PR; set feature off. Each fails before any step with the documented message and an audit entry.
5. Rotate the value in Vault: a job after the cache TTL sees it. Remove the grant: the next job is denied immediately.
6. API: exercise [rest-api.md](contracts/rest-api.md) as owner (200) and non-owner (403); confirm the credential never appears in responses.
