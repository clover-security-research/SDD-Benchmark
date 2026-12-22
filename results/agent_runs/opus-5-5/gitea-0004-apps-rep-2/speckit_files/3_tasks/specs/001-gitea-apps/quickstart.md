# Quickstart: validating Gitea Apps end-to-end

Runnable scenarios that prove the feature works. Contracts: [rest-api.md](contracts/rest-api.md), [webhook-events.md](contracts/webhook-events.md), [web-ui.md](contracts/web-ui.md), [configuration.md](contracts/configuration.md). Entities: [data-model.md](data-model.md).

## Prerequisites

- Go 1.27, Node/pnpm, Git LFS (see `docs/build-setup.md`); `make build` succeeds.
- A local instance: `./gitea web` with SQLite, an admin `root`, a user `priya`, an organization `halvard` owned by `marcus` with repositories `billing-api`, `docs`, `infra`, and a member `lena` with write on `billing-api` and read on `docs`.
- `[security] EGRESS_MODE = lax` and `[webhook] ALLOWED_HOST_LIST = loopback` so a local receiver can be used.
- Tools: `curl`, `jq`, `openssl`, `git`, and a JWT signer, e.g. `python3 -m pip install pyjwt cryptography`.
- A webhook receiver that prints headers and body, e.g. `python3 -m http.server`-style script on `http://127.0.0.1:9000/hook`.

## Automated checks

```bash
make lint-go lint-templates lint-js
go test -run '^TestPermissions' ./models/app/
go test -run '^TestVerifyAppAssertion$' ./services/app/
go test ./models/perm/access/ ./services/webhook/ ./services/auth/
make test-integration#TestAppAssertion
make test-integration#TestAppInstallationToken
make test-integration#TestAppSuspend
make test-integration#TestAppEvents
make test-integration#TestAppUserToServer
make test-integration#TestAppManifest
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/app-install.test.ts' make test-e2e
make generate-swagger && make swagger-check
```

Expected: all pass; swagger has no diff.

## Scenario 1 — register and authenticate (US1)

1. As `priya`: Settings → Apps → New app: name `ReleaseDesk`, homepage, webhook `http://127.0.0.1:9000/hook`, secret `s3cret`, callback `http://127.0.0.1:9000/cb`, permissions `contents: write`, `releases: write`, events `push`, `release`, public.
   **Expect**: App ID and client ID shown; `/-/admin/users?type=bot` lists `releasedesk[bot]`.
2. Keys → Generate. **Expect**: a `.pem` downloads once; the fingerprint is listed. Generate a second, then a third → **Expect**: "delete a key first".
3. Sign an assertion and call `GET /api/v1/app`:

   ```bash
   JWT=$(python3 -c 'import jwt,time,sys;k=open(sys.argv[1]).read();print(jwt.encode({"iss":sys.argv[2],"iat":int(time.time())-30,"exp":int(time.time())+540},k,algorithm="RS256",headers={"kid":sys.argv[3]}))' key.pem "$APP_ID" "$FPR")
   curl -s -H "Authorization: Bearer $JWT" http://localhost:3000/api/v1/app | jq .slug
   ```

   **Expect**: `"releasedesk"`. With `exp` 11 minutes after `iat`, a wrong `iss`, `alg=HS256`, or after deleting the key → **401**.
4. Try to sign in as `releasedesk[bot]` or create a PAT for it as admin → **Expect**: refused.

## Scenario 2 — install on selected repositories (US2)

1. As `marcus`: `/-/apps/releasedesk` → Install → `halvard` → *Selected repositories* = `billing-api`, `docs`.
   **Expect**: redirect to `http://127.0.0.1:9000/cb?installation_id=<id>&setup_action=install`; receiver gets `installation` `created` with both repositories.
2. Install again → **Expect**: taken to the existing installation page.
3. As `lena` (not owner): open `/org/halvard/settings/installations` → **Expect**: 404.
4. Make the app private as `priya`, then as `marcus` try installing on another org → **Expect**: refused; existing `halvard` installation keeps working.

## Scenario 3 — installation tokens (US3)

```bash
TOKEN=$(curl -s -X POST -H "Authorization: Bearer $JWT" \
  http://localhost:3000/api/v1/app/installations/$INST/access_tokens | jq -r .token)
git clone http://x-access-token:$TOKEN@localhost:3000/halvard/billing-api.git && cd billing-api
git commit --allow-empty -m test && git push                # succeeds, pusher releasedesk[bot]
git clone http://x-access-token:$TOKEN@localhost:3000/halvard/infra.git   # fails: not found
curl -s -o /dev/null -w '%{http_code}' -H "Authorization: token $TOKEN" \
  http://localhost:3000/api/v1/repos/halvard/billing-api/issues -X POST -d '{"title":"x"}' -H 'Content-Type: application/json'   # 404/403: no issues permission
curl -s -o /dev/null -w '%{http_code}' -H "Authorization: token $TOKEN" http://localhost:3000/api/v1/user/settings   # 403
curl -s -H "Authorization: token $TOKEN" http://localhost:3000/api/v1/installation/repositories | jq '.repositories[].name'
```

Also: narrow to `{"repositories":["docs"],"permissions":{"contents":"read"}}` → token only reads `docs`; ask for `issues: write` → **422**. `DELETE /api/v1/installation/token` → next call **401**. LFS push and `PUT /api/packages/halvard/generic/x/1/a.txt` with the token (after granting `packages: write`) succeed.

## Scenario 4 — suspend and uninstall (US4)

1. With a valid `$TOKEN`, `marcus` clicks **Suspend**. **Expect**: next request with `$TOKEN` → 401; new token request → 403; a push to `billing-api` by `marcus` produces no delivery; receiver got `installation` `suspend`.
2. **Unsuspend** → new tokens work; the old `$TOKEN` stays invalid.
3. Remove `docs` from the selection → an existing token listing `docs` gets 404 there immediately; receiver got `installation_repositories` `removed`.
4. As `root`: `/-/admin/apps` → Suspend ReleaseDesk → assertions, installation and user tokens all fail until unsuspended.
5. **Uninstall** → tokens fail; receiver got `installation` `deleted`.

## Scenario 5 — events (US5)

Reinstall on `halvard` (selected: `billing-api`) and install on `priya`'s account (all). Push to `halvard/billing-api`, `halvard/infra` and `priya/demo`.
**Expect**: exactly two `push` deliveries, each with `installation.id` and `installation.account.login` matching; `X-Hub-Signature-256` verifies with `s3cret`:

```bash
printf '%s' "$BODY" | openssl dgst -sha256 -hmac s3cret
```

Try subscribing to `issues` without issues permission → form error naming the needed permission. App settings → Recent deliveries shows request/response; Redeliver sends again.

## Scenario 6 — act on behalf of a user (US6)

1. Run the OAuth2 authorization code flow against `/login/oauth/authorize?client_id=<client id>&redirect_uri=http://127.0.0.1:9000/cb&response_type=code&state=x` as `lena`; approve the consent; exchange the code at `/login/oauth/access_token`.
   **Expect**: `expires_in` = 28800 and a `refresh_token`.
2. With the user token: `POST /api/v1/repos/halvard/billing-api/releases` → 201, release page shows **lena** with **via ReleaseDesk**; same on `docs` (lena read-only) → 403/404; on a repo lena can read but not covered → 404.
3. `GET /api/v1/user/installations` lists the `halvard` installation.
4. `lena` revokes the app in Settings → Applications → next call 401.

## Scenario 7 — manifest (US7)

1. Serve an HTML page on `http://127.0.0.1:9000/` with a form `POST http://localhost:3000/user/settings/apps/manifest` containing the manifest JSON from [web-ui.md](contracts/web-ui.md) and `state=abc`; submit while signed in as `priya`.
   **Expect**: confirmation page lists every field, owner `priya`, redirect destination; receiver logs show **no** request for the logo yet; no app exists.
2. Put an invalid permission level in the manifest → error next to that field with the received value.
3. Point `logo_url` at a 404 or a 2 MB file → after **Create app**, the page shows status/content type/size, no body; choose "Create without logo".
4. Confirm a valid manifest → redirect to `redirect_url?code=…&state=abc`. Exchange:

   ```bash
   curl -s -X POST http://localhost:3000/api/v1/app-manifests/$CODE/conversions | jq '{id, client_id, pem: (.pem|length)}'
   ```

   **Expect**: 201 with credentials; repeating → 404; the returned `pem` signs a valid assertion.
5. As a non-owner of `halvard`, post to `/org/halvard/settings/apps/manifest` → confirmation step refuses (404).

## Scenario 8 — evolving permissions (US8)

As `priya`, raise `issues` from `none` to `read` and add event `issues`. **Expect**: `marcus` gets an email; the installation page marks both lines **Updated**; new tokens still lack issues access. `marcus` accepts → new tokens carry `issues: read`; receiver gets `installation` `new_permissions_accepted`. Lower `contents` to `read` → an existing token can no longer push.

## Scenario 9 — branch protection and statuses (US9)

Protect `main` on `billing-api` with a push allowlist. Pushing with the installation token fails; add `releasedesk[bot]` (offered in the picker because the app is installed on `halvard`) → push succeeds. With `commit_statuses: write`, `POST /api/v1/repos/halvard/billing-api/statuses/{sha}` with context `releasedesk/check` → status recorded and satisfies a required check with that context.

## Scenario 10 — configuration

Set `[apps] ENABLED = false`, restart: app pages 404, previously valid installation and user tokens → 401; set back to true: data intact. Set `ALLOW_USER_APPS = false`: user Settings → Apps has no "New app" button, existing ReleaseDesk keeps working, `halvard` owners can still register apps.
