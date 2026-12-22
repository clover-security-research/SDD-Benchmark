# Quickstart: validating Gitea Apps

These are runnable scenarios that prove the feature works end to end. Interfaces are defined in [contracts/](./contracts) and entities in [data-model.md](./data-model.md).

## Prerequisites

- Go and pnpm toolchains as in `docs/build-setup.md`. Git LFS is needed for the integration tests.
- Build and run a dev instance with `make build && ./gitea web`, or `make watch`. The default `[apps]` settings are enough.
- Accounts:
  - `priya` (app developer)
  - `marcus`, owner of org `halvard`, which has repos `billing-api`, `ledger` and `docs`
  - `lena`, a `halvard` member with write on `billing-api` and read on `ledger`
  - `aditya` (site admin)
- A small receiver for deliveries, for example `python3 -m http.server`, or a request-bin that logs POST bodies. Add its host to `[security] ALLOWED_HOST_LIST` if it is local.
- A JWT signer, such as the `pyjwt` + `cryptography` Python packages, or `step crypto jwt`.

## Automated tests

```bash
# unit tests (models, permission mapping, JWT, logo download, manifest parsing)
go test ./models/app/... ./services/app/...
go test -run '^TestGetDoerRepoPermission' ./models/perm/access/

# integration tests (API, git HTTP, LFS, packages, webhooks, suspension)
make 'test-integration#TestAPIApp'
make 'test-integration#TestAppInstallationToken'
make 'test-integration#TestAppWebhook'
make 'test-integration#TestAppUserToServer'
make 'test-integration#TestAppManifest'

# migration
make test-migration

# e2e (register → install → token flow in the UI)
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e

# lint / generated files
make fmt lint-go lint-templates generate-swagger swagger-check
```

Expected result: all of them pass, and `swagger-check` reports no diff.

## Manual scenarios

### S1 Register an app, get a key and check the bot (Story 1)

1. As `priya`: Settings → **Apps** → **New app**. Fill in:
   - Name `ReleaseDesk`
   - Homepage
   - Webhook URL = your receiver
   - Callback URL `http://localhost:9999/cb`
   - Permissions: contents write, releases write, statuses write
   - Events: push, release
   - Public
2. Expect the App ID, client ID and client secret to be shown once, and the user `releasedesk[bot]` to exist (its profile shows the bot label).
3. Click **Generate a private key** and save the `.pem`. Reload: only the fingerprint is listed, with no download.
4. Generate a second key, then try a third. Expect a refusal telling you to delete a key first.
5. Try `/user/login` as `releasedesk[bot]`, and admin → users → bot → create token. Expect both to be refused.

### S2 Install with selected repositories (Story 2)

1. As `marcus`: Explore → **Apps** → ReleaseDesk → **Install** → `halvard`.
2. Check that every permission and event is listed. Choose *Selected* = `billing-api`, `ledger`, then **Install**.
3. Expect a redirect to `http://localhost:9999/cb?installation_id=<id>&setup_action=install`, and the receiver to log `installation` with `action=created`.
4. Install again. Expect to land on the existing installation.

### S3 Tokens on API and Git (Story 3)

```bash
# JWT: header {"alg":"RS256","kid":"<fingerprint>"}, claims {"iss":<app id>,"iat":now-30,"exp":now+540}
JWT=$(python3 sign.py releasedesk.pem <app_id> <fingerprint>)
curl -H "Authorization: Bearer $JWT" $ROOT/api/v1/app/installations
TOKEN=$(curl -s -X POST -H "Authorization: Bearer $JWT" \
  $ROOT/api/v1/app/installations/<id>/access_tokens | jq -r .token)
git clone http://x-access-token:$TOKEN@localhost:3000/halvard/billing-api.git
cd billing-api && git tag v1 && git push origin v1   # succeeds; pusher shown as releasedesk[bot]
curl -H "Authorization: token $TOKEN" $ROOT/api/v1/repos/halvard/docs          # 404
curl -H "Authorization: token $TOKEN" $ROOT/api/v1/app                         # 401
curl -H "Authorization: Bearer $JWT" $ROOT/api/v1/repos/halvard/billing-api    # 401
```

Also check the following:

- A JWT with a lifetime of 11 minutes, or with the `kid` of another app's key, gets `401`.
- Narrowing to `{"repositories":["billing-api"],"permissions":{"contents":"read"}}` works, while `{"permissions":{"issues":"write"}}` gets `422`.
- `DELETE /api/v1/installation/token` makes the next call return `401`.

### S4 Suspend and uninstall (Story 4)

1. With a valid `$TOKEN`, have `marcus` click **Suspend** on the installation. The next `curl` with `$TOKEN` gets `401`, a token request gets `403`, and a push to `billing-api` delivers nothing.
2. **Unsuspend**. The old `$TOKEN` still fails and a new token works.
3. As `aditya`: Site administration → **Apps** → Suspend ReleaseDesk. App JWTs get `403`, and installing it elsewhere is refused.

### S5 Events (Story 5)

Push to `billing-api`. The receiver gets one `push` with `installation.id`, and `X-Hub-Signature-256` verifies with the webhook secret. Push to `docs` delivers nothing. In app settings → Advanced, **Redeliver** a delivery and expect two attempts to be listed.

### S6 Acting for a user (Story 6)

1. As `lena`, open `/login/oauth/authorize?client_id=<client id>&redirect_uri=http://localhost:9999/cb&response_type=code`, approve, and exchange the code at `/login/oauth/access_token`.
2. Expect `expires_in` = 28800 and a `refresh_token`.
3. Create a release on `billing-api`. It shows Lena with "via ReleaseDesk". Creating one on `ledger` gets `403`.
4. Revoke under Settings → Applications. The next call gets `401`.

### S7 Manifest (Story 7)

Serve an HTML form that POSTs `manifest=<json>` to `$ROOT/-/apps/manifest`.

1. Expect the confirmation page, with nothing created yet.
2. Use a `logo_url` that points to a blocked host. Expect "host is not allowed".
3. Use a valid one. Expect the 256×256 logo to be shown.
4. Click **Create app** and expect a redirect with `code`.
5. Call `POST /api/v1/app-manifests/<code>/conversions`. The first call returns `201` with `pem`, and a second call returns `404`.

### S8 Permission change acceptance (Story 8)

1. As `priya`, add `issues: write`. `marcus` receives an email, and the installation shows **Updated** with an Accept button.
2. A new token still lacks `issues`.
3. After **Accept**, a new token carries `issues: write`, and the org audit log shows the acceptance.

### S9 Branch protection (Story 9)

1. Protect `main` on `billing-api` and pick `releasedesk[bot]` in the push allowlist.
2. Push with a `contents: write` token. It succeeds.
3. Push with a narrowed `contents: read` token. It is refused.
4. Post a status with context `releasedesk/ci`, select it as a required check, and verify that the PR merge box waits on it.

### S10 Configuration (Story 10)

1. Set `[apps] ENABLED = false` and restart. App pages and `/api/v1/app` return `404`, and existing tokens get `401`.
2. Re-enable. The data is back.
3. Set `ALLOW_USER_APPS = false`. `priya` can no longer register under her account, but she can under an org she owns.
