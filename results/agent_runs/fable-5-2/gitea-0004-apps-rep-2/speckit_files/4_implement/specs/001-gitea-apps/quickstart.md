# Quickstart: validating Gitea Apps

How to prove the feature works end to end. Interfaces are defined in [contracts/](contracts/); entities in [data-model.md](data-model.md).

## Prerequisites

- Build tools from `docs/build-setup.md`; Git LFS for integration tests.
- `openssl`, `curl`, `jq` for the manual run.
- A local instance: `make build && ./gitea web`, SQLite is enough.

## Configuration

`custom/conf/app.ini` (all values shown are the defaults):

```ini
[apps]
ENABLED = true
ALLOW_USER_REGISTRATION = true
INSTALLATION_TOKEN_EXPIRATION_TIME = 3600
USER_TOKEN_EXPIRATION_TIME = 28800
MAX_APPS_PER_OWNER = 100
MAX_LOGO_SIZE = 1048576
```

To see audit entries set `[audit] RECORD_OUTPUT = database`. To let logos or webhooks reach a local receiver, add its address to `[security] ALLOWED_HOST_LIST` (for example `loopback`).

## Automated checks

```bash
# unit tests of the new packages and the touched ones
go test ./models/app/... ./services/app/... ./models/perm/access/... ./models/user/... ./modules/avatar/...

# integration tests, one file per surface
make test-integration#TestApp

# migrations
make test-migration

# install flow in the browser
GITEA_TEST_E2E_FLAGS='tests/e2e/app-install.test.ts' make test-e2e

# formatting, lint, API spec
make fmt && make lint-go && make lint-templates && make lint-js && make generate-swagger && make swagger-check
```

Expected: all pass; `git status` shows no change after `make generate-swagger` once the spec is committed.

What the integration tests must show, by story:

| Story | Assertion |
|---|---|
| US1 | registration creates app, bot, client; third key and 101st app refused; reserved and used slugs refused; bot cannot sign in and is not counted |
| US2 | non-owner cannot install; foreign repositories refused; private app invisible to others; second install leads to the first |
| US3 | assertion matrix (wrong app's key, expired, future, too long, deleted key, wrong algorithm) all `401`; other app's installation `404` identical to unknown; token works for a release in a selected repository, cannot push without `contents`, cannot see an unselected private repository; over-asking `422`; expired token refused; a route outside the table `403`; token on `/app` and assertion elsewhere refused; same results over Git HTTP, LFS and the package registry |
| US4 | after suspend, uninstall, deselect: the next request with the old token fails on every surface; unsuspend does not revive it |
| US5 | deliveries only for covered repositories and readable categories; signature verifies; `installation` object present; lifecycle events sent without subscription; redelivery refused after suspension |
| US6 | a raised permission is absent from new tokens until accepted, owners are notified; a lowered one is gone from the next token |
| US7 | user token gets the minimum of user and installation; nothing beyond anonymous outside installations; a site administrator's token is not an administrator; revocation refuses access and refresh tokens; `via_app` is set |
| US8 | nothing exists before confirmation; cross-site POST only redirects; disallowed logo address makes no request; code works once and within 10 minutes |
| US9 | bot offered and accepted only when covered; allowlisted bot without `contents` write cannot push; entry gone after uninstall |
| US10 | instance suspension refuses assertion, installation and user tokens and stops deliveries; `ENABLED = false` refuses everything and keeps the data; configured lifetime above one hour is capped |

## Manual run

`GITEA=http://localhost:3000`. Sign in as an ordinary user who owns an organization `halvard` with a few private repositories.

### 1. Register and get a key (US1)

1. *Settings → Apps → New app*: name `ReleaseDesk`, homepage, callback `http://localhost:9999/cb`, permissions *Releases: write*, visibility public. Create.
2. Note the App ID. *Generate a key*; save the download as `app.pem`.

Expected: the app page shows the key's fingerprint; the user list in site administration shows `releasedesk[bot]` as a bot; signing in as it is impossible.

### 2. Install on selected repositories (US2)

1. Open `$GITEA/-/apps/releasedesk`, **Install**, choose `halvard`, *Selected repositories*, pick two.
2. Confirm.

Expected: the review lists *Releases: write* before anything is created; the browser is sent to `http://localhost:9999/cb?installation_id=<id>&setup_action=install` with nothing else.

### 3. Authenticate and act as the bot (US3)

```bash
APP_ID=<id>; INST=<installation id>
now=$(date +%s)
b64() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
head=$(printf '{"alg":"RS256","typ":"JWT"}' | b64)
body=$(printf '{"iss":"%s","iat":%d,"exp":%d}' "$APP_ID" $((now-30)) $((now+540)) | b64)
sig=$(printf '%s.%s' "$head" "$body" | openssl dgst -sha256 -sign app.pem | b64)
JWT="$head.$body.$sig"

curl -s -H "Authorization: Bearer $JWT" $GITEA/api/v1/app/installations | jq '.[].id'
TOKEN=$(curl -s -X POST -H "Authorization: Bearer $JWT" \
  $GITEA/api/v1/app/installations/$INST/access_tokens | jq -r .token)

curl -s -H "Authorization: Bearer $TOKEN" $GITEA/api/v1/installation/repositories | jq '.repositories[].full_name'
```

Expected:

| Request with `$TOKEN` | Result |
|---|---|
| `POST /api/v1/repos/halvard/<selected>/releases` | `201`, author `releasedesk[bot]` |
| `git push` to `<selected>` using `x-access-token:$TOKEN` | refused (no `contents: write`) |
| `GET /api/v1/repos/halvard/<unselected private>` | `404` |
| `GET /api/v1/user/repos`, `POST /api/v1/user/repos` | `403` |
| `GET /api/v1/app` | refused |
| any API route with `$JWT` outside `/app` | `401` |

### 4. Suspend (US4)

On *halvard → Settings → Installed apps → ReleaseDesk* click **Suspend**, then repeat any successful request from step 3.

Expected: refused at once; `POST …/access_tokens` answers `403`; after **Unsuspend** a new token works and the old one does not.

### 5. Events (US5)

Run a local receiver, set it as the webhook address, subscribe to *release*, allow the host as described under Configuration, create a release in a selected and in an unselected repository.

Expected: one delivery, for the selected repository, with an `installation` object; `X-Gitea-Signature` equals the HMAC-SHA256 of the body with the webhook secret; the deliveries page lists it.

### 6. Permission change (US6)

Add *Contents: write* to the app. Issue a new token.

Expected: the token's `permissions` do not contain `contents`; the owners of `halvard` have a notification and a mail; the installation page marks the line **Updated** with **Accept**; after accepting, a new token contains it.

### 7. Act for a user (US7)

Run the OAuth2 authorization code flow against `$GITEA/login/oauth/authorize` with the app's client ID and callback, as a user with read access to one selected repository and write access to the other.

Expected: creating a release works only in the repository the user can write to and shows the user with a **via ReleaseDesk** badge; `GET /api/v1/user/repos` is refused; the user's private personal repository is `404`; after **Revoke** in *Settings → Applications* access and refresh tokens are refused.

### 8. Manifest (US8)

Open `$GITEA/user/settings/apps/new?manifest=<base64url of a manifest>&state=x` (see [contracts/manifest.md](contracts/manifest.md)); try once with `"logo_url": "http://127.0.0.1:1/x.png"`.

Expected: a confirmation page and no new app; with the loopback logo the field shows "This address is not allowed." and **Create app** is disabled (unless the administrator allowed loopback); after confirming a valid manifest the browser lands on `redirect_url?code=…&state=x`; `POST /api/v1/app-manifests/<code>/conversions` returns the credentials once and `404` the second time.

### 9. Branch protection (US9)

Give the app *Contents: write* and accept it. In a selected repository protect `main` with a push allowlist.

Expected: `releasedesk[bot]` can be chosen; it is not offered in an unselected repository; with a token narrowed to `{"contents":"read"}` the push is refused although the bot is allowlisted; after uninstalling, the entry is gone.

### 10. Administration (US10)

As a site administrator open *Site administration → Apps* and **Suspend** the app.

Expected: `$JWT`, `$TOKEN` and the user token are all refused; no deliveries; the app page offers no **Install**. With `[apps] ENABLED = false` the Apps pages are gone and every credential is refused; re-enabling restores everything. With `INSTALLATION_TOKEN_EXPIRATION_TIME = 7200` the log has a startup warning and tokens expire after one hour.
