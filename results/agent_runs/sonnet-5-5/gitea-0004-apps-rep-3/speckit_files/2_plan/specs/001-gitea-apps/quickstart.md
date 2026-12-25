# Quickstart: validating Gitea Apps

Prerequisites: Go toolchain and Node per `docs/development.md`; a dev instance with `[app] ENABLED = true`.

## Build and static checks
```bash
make fmt && make lint-go && make lint-templates && make lint-js
make generate-swagger
```

## Automated tests
```bash
go test -run 'TestApp' ./models/app/ ./services/app/ ./services/auth/ ./modelmigration/v29/
GITEA_TEST_E2E_FLAGS='app-install' make test-e2e
```
Integration tests (`tests/integration/app_*_test.go`) per story: `make test-sqlite#TestApp...` (see `make help`).

## Manual end-to-end scenarios
1. **Install and act as bot (US1)**: register an app, generate a key (PEM shown once), install on an org with two repositories, sign a JWT, `POST /api/v1/app/installations/{id}/access_tokens`, create an issue on a selected repository (succeeds, author `<slug>[bot]`), on an unselected one (404/403). Token asking for extra permissions returns 422.
2. **Suspend (US2)**: suspend the installation; the same token fails on the next request; unsuspend and issue a new token.
3. **Events (US3)**: subscribe to push, push to covered and uncovered repositories; one signed delivery for the covered one; check Recent deliveries and redelivery.
4. **Manifest (US4)**: post a manifest with a redirecting logo URL, confirm, exchange the code (201), exchange again (404).
5. **User token (US5)**: authorize through `/login/oauth/authorize`, write to a repository where the user has write, read-only denied on one with read; badge "via <app>" shown.
6. **Approval (US6)**: raise a permission on the app; installation keeps the old level and shows **Updated** until approved.
7. **Protection (US7)**: add the bot to a push allowlist; `contents: write` token pushes, `contents: read` fails.
8. **Admin (US8)**: switch off user registration and confirm ordinary users are refused; check audit log entries from FR-032.

Reference: [REST contract](contracts/rest-api.md), [web and manifest](contracts/web-and-manifest.md), [data model](data-model.md).
