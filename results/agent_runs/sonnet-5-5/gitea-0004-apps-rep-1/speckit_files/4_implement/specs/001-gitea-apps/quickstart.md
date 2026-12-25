# Quickstart: validating Gitea Apps

Prerequisites: a built Gitea (`make build`), or just the test tooling in `docs/testing.md`. Entities are described in [data-model.md](data-model.md), endpoints in [contracts/](contracts/).

## Automated
```bash
go test -run 'Apps' ./models/apps/ ./services/apps/ ./services/auth/ ./services/webhook/
make test-integration#TestApps       # SQLite by default
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e
make test-migration                  # v370 migration test
make lint-go lint-templates lint-js && make generate-swagger
```

## Manual scenarios (run `make watch` or `./gitea web`)
1. **Register and authenticate (US1)**: Settings → Apps → New app, generate a key and save the PEM. Sign a JWT with `kid` set to the fingerprint and `iss` to the App ID. `GET /api/v1/app/installations` returns 200, a JWT older than 10 min or signed with a deleted key returns 401, and a JWT sent to `/api/v1/user` returns 401.
2. **Install with scope (US2)**: install on an org with 3 selected repositories, request a token and confirm it reads those 3 and gets 404 on a fourth. Change the selection and confirm an existing token follows at once.
3. **Suspend (US3)**: suspend the installation, then a token request returns 401 on API and `git clone`, and no webhooks arrive. Unsuspend and obtain a new token.
4. **Webhooks (US4)**: subscribe to push, push in a covered repository, verify one signed delivery with `installation`, and redeliver from Recent deliveries.
5. **Manifest (US5)**: post a manifest, confirm, exchange the code twice (the second gets 404), try an unreachable logo and see the status and excerpt next to the field.
6. **User token (US6)**: authorize via the OAuth2 flow, create a release in an installed repository and see the author with "via" badge, then read a repository without the app and get 404.
7. **Permission increase (US7)**: add a permission to an installed app, see owners notified, the Updated marker, and a new token that lacks it until approved.
8. **Branch protection (US8)**: add the bot to a merge allowlist, merge with its token, and post a commit status that satisfies a required check.
9. **Admin (US9)**: set `[apps] ALLOW_USER_APPS=false` and confirm a normal user cannot register but an org owner can. Suspend an app from Site administration → Apps.
10. **Regression (FR-038)**: existing OAuth2 apps, personal tokens and machine users still work (run `TestAPIOAuth2*` and token integration tests).
