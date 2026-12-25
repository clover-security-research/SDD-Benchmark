# Quickstart: Validate Gitea Apps

Scenarios proving the feature end to end. Formats are in [contracts/](contracts/).

## Setup

Requires Go, Node.js, pnpm, Git LFS, `openssl`, `curl` and `jq`.

```bash
make build
GITEA_RUN_MODE=dev ./gitea web
```

Create users `priya`, `marcus`, `lena`, a site administrator, organization `halvard` owned by `marcus`, and private repositories `halvard/a` and `halvard/b`. Give `lena` write on `a` and read on `b`. To receive events locally, allow the address, e.g. `[security] ALLOWED_HOST_LIST = loopback`.

```bash
export GITEA=http://localhost:3000 APP_ID=<id> KEY=app.pem
b64() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
assertion() {
  now=$(date +%s)
  h=$(printf '{"alg":"RS256","typ":"JWT"}' | b64)
  p=$(printf '{"iss":"%s","iat":%d,"exp":%d}' "$APP_ID" $((now-30)) $((now+540)) | b64)
  printf '%s.%s.%s' "$h" "$p" "$(printf '%s.%s' "$h" "$p" | openssl dgst -sha256 -sign "$KEY" -binary | b64)"
}
```

## 1. Register and authenticate (US1)

As `priya`, register a public app with *contents: read* and *issues: write*, and generate a key.

```bash
curl -s -H "Authorization: Bearer $(assertion)" $GITEA/api/v1/app | jq .slug
```

**Expect**: the slug; `<slug>[bot]` exists; the private key cannot be downloaded again; a third key is refused. Setting `APP_ID` to another app gives the same 401 as an invalid signature.

## 2. Install and use a token (US2, US3)

As `marcus`, install on `halvard/a` only.

```bash
ID=$(curl -s -H "Authorization: Bearer $(assertion)" $GITEA/api/v1/app/installations | jq '.[0].id')
TOKEN=$(curl -s -X POST -H "Authorization: Bearer $(assertion)" $GITEA/api/v1/app/installations/$ID/access_tokens | jq -r .token)
git clone http://x-access-token:$TOKEN@localhost:3000/halvard/a.git
curl -s -o /dev/null -w '%{http_code}\n' -H "Authorization: Bearer $TOKEN" $GITEA/api/v1/repos/halvard/b
```

**Expect**: clone works, push fails, `b` gives 404. An issue created with the token is authored by the bot. `/user/emails` and `/repos/halvard/a/hooks` give 403.

## 3. Stop it (US4)

As `marcus`, press **Suspend**, then repeat the requests from scenario 2.

**Expect**: 401 for the token on the API, Git, LFS and packages; no new token; after **Unsuspend** the old token still fails and a new one works.

## 4. Raise a permission (US5)

As `priya`, change *contents* to write.

**Expect**: `marcus` gets a notification and email; new tokens stay read-only until he approves. Lowering it applies to an existing token at once. Raising it again needs approval again.

## 5. Events (US6)

Subscribe to pushes, and push to `a` and `b`.

**Expect**: one delivery, for `a`, with a valid signature and `installation.id`. A redelivery after suspension is not sent.

## 6. Act for a user (US7)

Authorize as `lena` with the OAuth2 code flow; the app has *issues: write* and covers `a` and `b`.

**Expect**: issues are authored by Lena with the badge; labels can be changed in `a` but not `b`, where she only reads; `/user` has no email; a repository outside the installation gives 404. Signing in from a second browser does not break the first; reusing a refresh token revokes both.

## 7. Manifest (US8)

Serve a page from another host name that posts the form in [contracts/manifest.md](contracts/manifest.md).

**Expect**: nothing is created before **Create app**; signing in midway does not lose the manifest; the code works once. A logo on `http://169.254.169.254/` or redirecting there shows only "not allowed".

## 8. Requests, oversight, protected branches (US9, US10)

**Expect**: a second request for the same app sends no notification; instance-wide suspension stops all installations and `marcus` cannot lift it; the bot can be allowlisted on `a` only, pushes there with *contents: write*, and its approval does not count.

## Automated checks

```bash
go test ./models/app/... ./services/app/... ./models/perm/access/ ./routers/api/v1/
make test-integration#TestApp
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e
make test-migration
make fmt lint-go lint-js lint-templates generate-swagger swagger-validate
```

Run integration and migration tests on MySQL, PostgreSQL and MSSQL too, as in [docs/testing.md](../../docs/testing.md).

## Companion documentation

For the documentation repository. **No pull request has been opened yet**; add the links here when they are.

| Pull request | Content | Link |
|---|---|---|
| Configuration cheat sheet | `[apps]` and `[cron.cleanup_apps]` from [configuration.md](contracts/configuration.md) | not opened |
| Developer guide | First draft below | not opened |
| Owner and administrator guides | First draft below | not opened |

### Draft: developer guide

- Register an app in the settings of an account, or let your site propose one with a [manifest](contracts/manifest.md). Generate a private key and store it safely, it can be downloaded only once.
- Sign an RS256 JWT with `iss` (client ID or app ID), `iat` and `exp`, valid for at most 10 minutes. Exchange it at `POST /api/v1/app/installations/{id}/access_tokens` for a token, and use that for the API, Git over HTTP and packages.
- **Never trust `installation_id` from the redirect after an installation.** Anybody can call the address with any number. Sign the user in and check that the installation is in `GET /api/v1/user/installations`, and additionally that the user owns the account if your site lets them manage it.
- Verify `X-Gitea-Signature` of every event with the webhook secret.
- Tokens stop working when an app is suspended or uninstalled, so be prepared for 401 and request a new one.

### Draft: guide for owners

- Read the permissions before installing an app. Write access to *contents* includes workflow files.
- With selected repositories, an app cannot create packages, nor read the Alpine, Arch, Debian and RPM indexes, because these list all packages of the account. It can publish new versions of packages linked to a selected repository.
- Additional permissions need your approval. **Suspend** ends all access at once.
- Let an organization own apps used in production. An app stops when the account of its owner is deactivated.

### Draft: guide for administrators

- `[apps] ENABLED = false` refuses all app credentials and keeps the data. **Site administration → Apps** suspends a single app on the whole instance.
- Logos on internal servers need an entry in `[security] ALLOWED_HOST_LIST`.
- Router logs contain request paths, and therefore the addresses of manifests and their exchange codes. A code works once and for at most 10 minutes.

## Notes on validation

- The full SQLite integration suite passes except `TestGPGGit`, and all unit tests pass except `services/gitproxy` (`TestRun` hangs). Both fail in the same way without this feature in the environment used.
- The browser tests ran in Chromium, Firefox and WebKit, partly with `GITEA_TEST_E2E_TIMEOUT_FACTOR=4` because the host was overloaded.
