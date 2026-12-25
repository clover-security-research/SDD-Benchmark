# Quickstart: validating Gitea Apps

Prerequisites: `make build`, SQLite default, Git LFS installed. Contracts: [contracts/](contracts/); entities: [data-model.md](data-model.md).

## Automated

```bash
go test -run 'App' ./models/app/... ./services/app/... ./services/auth/...
make test-integration#TestApp     # tests/integration/app_*_test.go
go test ./modelmigration/v1_27/...
make lint-go lint-templates
make generate-swagger && make swagger-validate
GITEA_TEST_E2E_FLAGS='tests/e2e/app-install.test.ts' make test-e2e
```

Run the existing suites too (`make test-backend`) to confirm SC-009.

## Manual end to end

1. Start Gitea (`make watch` or the built binary) with `[apps] ENABLED = true`. Sign in as user `priya`, create org `acme` with owner `marcus`.
2. **Register (US1)**: as `priya` create app `releasedesk` with `releases: write`, push event. Expect bot `releasedesk[bot]`, App ID, client ID/secret, then generate a key and download the PEM.
3. **Install (US1)**: as `marcus` open `/apps/releasedesk`, install on `acme` with two selected repos. Expect the callback redirect with `installation_id`; a non-owner is refused; a private app is refused for `acme`.
4. **Token (US2)**: sign an RS256 JWT (`iss` = App ID, 9 min) and call `GET /api/v1/app/installations`, then `POST .../access_tokens`. Create a release in a covered repo (author `releasedesk[bot]`); a request on an uncovered repo and on `/user` returns 403/404.
5. **Cut-off (US3)**: suspend the installation; the same token must fail on the next request, token issue is refused, no pushes are delivered. Unsuspend, new token works.
6. **Manifest (US4)**: POST a manifest to `/user/apps/new` from a static HTML page, confirm, exchange the code once (second exchange 404). Use a logo URL returning 404 and one on a blocked host to see the field errors.
7. **User token (US5)**: authorize via `/login/oauth/authorize` as a user with read on repo A and write on repo B; release creation works only on B and shows "via releasedesk".
8. **Events (US6)**: push to a covered and an uncovered repo; one signed delivery appears in Recent deliveries; redeliver it.
9. **Widening (US7)**: add `issues: write` to the app; installation owner gets a notification and **Updated**; a new token lacks the permission until approved.
10. **Protection (US8)**: add `releasedesk[bot]` to a merge allowlist; merge a PR with its token; required status from the bot blocks merge.
11. **Admin (US9)**: toggle each `[apps]` setting; confirm the audit log entries contain no secrets; `INSTALLATION_TOKEN_LIFETIME = 3h` logs a warning and tokens last 1 h.

Expected outcomes map to the acceptance scenarios in [spec.md](spec.md).
