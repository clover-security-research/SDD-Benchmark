# Quickstart: Validating Gitea Apps

How to check that the feature works end to end. Endpoint details are in [contracts/](./contracts/), fields in [data-model.md](./data-model.md). The commands work once the feature is implemented; test names marked † are proposed and are created during implementation.

## Prerequisites

- Go and Node.js versions required by `go.mod` and `package.json`; `make`, `git`, `git-lfs`, `curl`, `jq`, `openssl`.
- A development instance with SQLite, built and started as described in `docs/development.md`:

  ```bash
  make build
  ./gitea web
  ```

- In `custom/conf/app.ini`, for local receivers and the audit check:

  ```ini
  [security]
  ALLOWED_HOST_LIST = loopback

  [audit]
  RECORD_OUTPUT = database
  ```

- Accounts: `admin` (site administrator), `priya`, `marcus` (owner of organization `halvard`), `lena` (member; *write* on `billing-api`, *read* on `payments`).
- Private repositories `halvard/billing-api`, `halvard/payments` and `halvard/internal`, each with one commit.
- A webhook receiver on `http://localhost:9000` that prints headers and bodies.

```bash
export GITEA=http://localhost:3000
export API=$GITEA/api/v1
```

### Making an assertion

Any JWT tool works. With `openssl`, given `APP_ID`, `KID` (the fingerprint shown in app settings) and the downloaded `key.pem`:

```bash
b64() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
assertion() {
  local now h p
  now=$(date +%s)
  h=$(jq -nc --arg k "$KID" '{alg:"RS256",typ:"JWT",kid:$k}' | b64)
  p=$(jq -nc --arg i "$APP_ID" --argjson n "$now" '{iss:$i,iat:$n,exp:($n+540)}' | b64)
  printf '%s.%s.%s' "$h" "$p" "$(printf '%s.%s' "$h" "$p" | openssl dgst -sha256 -sign key.pem | b64)"
}
```

## Scenario 1: Register and install (Story 1)

1. As `priya`, open **Settings → Apps → New app**. Create public app *ReleaseDesk* with *contents: write*, *releases: write*, *issues: read*, events *push* and *release*, webhook `http://localhost:9000/hook`, a webhook secret and a callback URL.
2. On **Keys**, generate a key and save it as `key.pem`; generate a second; try a third.
3. As `marcus`, open `/-/apps/releasedesk`, click **Install**, choose `halvard`, select `billing-api` and `payments`.
4. As `lena`, open the same install page for `halvard`.

**Expected**: the account `releasedesk[bot]` exists; the third key is refused with a reason; each permission is described in a sentence; **Install** is unavailable until a selection is made; the browser reaches the callback URL with `installation_id`; the installation page shows exactly two repositories; `lena` is refused.

## Scenario 2: Work as the app (Story 2)

```bash
curl -s -H "Authorization: Bearer $(assertion)" $API/app/installations | jq '.[].id'
export INST=<id>
TOKEN=$(curl -s -X POST -H "Authorization: Bearer $(assertion)" -H 'Content-Type: application/json' \
  -d '{"repositories":["billing-api"],"permissions":{"contents":"read"}}' \
  $API/app/installations/$INST/access_tokens | jq -r .token)

code() { curl -s -o /dev/null -w '%{http_code}\n' "$@"; }
code -H "Authorization: Bearer $TOKEN" $API/repos/halvard/billing-api/contents    # 200
code -H "Authorization: Bearer $TOKEN" $API/repos/halvard/payments                # 404
code -H "Authorization: Bearer $TOKEN" $API/repos/halvard/billing-api/issues      # 403
code -H "Authorization: Bearer $TOKEN" $API/user/keys                             # 403
code -H "Authorization: Bearer $TOKEN" $API/app                                   # 401
git -c credential.helper= ls-remote http://x:$TOKEN@localhost:3000/halvard/billing-api.git  # lists refs
git -c credential.helper= ls-remote http://x:$TOKEN@localhost:3000/halvard/payments.git     # refused
curl -s -H "Authorization: Bearer $TOKEN" $API/installation/repositories | jq .total_count  # 1
```

Also check: a push with this token is refused; asking for `internal`, or for *issues: write*, gives `422` and no token; `"repositories": []` gives `422`; an assertion with another app's ID as `iss` gives `401`; after `DELETE /installation/token` the token gives `401`.

## Scenario 3: Stop it (Story 3)

1. Issue a new token as above without a body, and start a job that uses it in a loop.
2. As `marcus`, click **Suspend** on the installation page and confirm.

**Expected**: the next API and Git request is refused; no new token can be issued (`403`); the receiver gets one `installation` / `suspended` event and nothing afterwards, even after a push; **Redeliver** on an older delivery is refused. After **Unsuspend**, access returns with the same selection, and the push made meanwhile is not sent.

3. As `admin`, suspend the app under **Site Administration → Apps**. `marcus` cannot lift it, and `GET /app` gives `403`.

## Scenario 4: Webhooks (Story 4)

Push to `billing-api` and to `internal`. **Expected**: one delivery, for `billing-api`, containing `installation.id` and `installation.account`, visible in **Deliveries**. Verify the signature against the raw body:

```bash
openssl dgst -sha256 -hmac "$WEBHOOK_SECRET" body.json   # equals X-Gitea-Signature
```

## Scenario 5: Act for Lena (Story 5)

1. As `lena`, open `/login/oauth/authorize?client_id=…&redirect_uri=…&response_type=code&state=x` and approve.
2. Exchange the code at `/login/oauth/access_token` with the client ID and secret, giving `USER_TOKEN`.
3. Create a release with a new tag in `billing-api`, then try the same in `payments`.

**Expected**: the first succeeds, with `lena` as author and **via ReleaseDesk**; the second gives `403`; `internal` gives `404`; userinfo contains no email; `GET /user/repos` lists only covered repositories. After **Revoke** in `lena`'s settings, the access token and the refresh token both fail.

Repeat step 3 with a site administrator who has no access to `payments`: it is refused as well.

## Scenario 6: Manifest (Story 6)

Serve this page from another origin, for example `python3 -m http.server 9001`:

```html
<form action="http://localhost:3000/-/app-manifests" method="post">
  <input name="state" value="abc">
  <textarea name="manifest">{"name":"Demo App","url":"http://localhost:9001",
"redirect_url":"http://localhost:9001/done","default_permissions":{"issues":"read"}}</textarea>
  <button>Create on Gitea</button>
</form>
```

**Expected**: the confirmation page appears and the user is still signed in; nothing exists until **Create app**; the browser returns with `code` and `state=abc`; the first exchange gives `201` with credentials and the second `404`.

```bash
code -X POST $API/app-manifests/$CODE/conversions
```

Logo checks, with `ALLOWED_HOST_LIST` empty and then `loopback`:

| `logo_url` | Empty list | `loopback` |
|---|---|---|
| Public image | stored and shown | stored and shown |
| `http://localhost:9001/logo.png` | "not allowed to connect", no request at the server | stored and shown |
| Public URL that redirects to `http://localhost:9001/…` | "not allowed to connect", no request | stored and shown |
| `http://localhost:9001/page.html` | "not allowed to connect" | status and content type; content withheld |

## Scenario 7: Change permissions (Story 7)

1. As `priya`, raise *issues* to *write* and remove *releases*.
2. Use a token issued **before** the change to create a release, and a new one to create an issue.

**Expected**: both are refused; `marcus` has a notification and an email; the page marks both lines **Updated**. After **Approve**, a new token can create the issue.

## Scenario 8: Repository and site administration (Stories 8 and 9)

- A repository admin who does not own `halvard` sees the **Apps** tab and requests an app; the owners are notified, nothing is installed, and a second request is refused.
- Protect `main`, add `releasedesk[bot]` to the push allowlist, and push with its token: accepted. Remove the repository from the installation: refused.
- Set `ALLOW_USER_APPS = false`: `priya` can no longer register an app by form, API or manifest; `marcus` can for `halvard`.
- Set `ENABLED = false`: every app credential is refused; set it back: the app works again.
- The audit log shows these actions without secrets: `sqlite3 data/gitea.db "select * from audit_event" | grep -cE 'gai_|BEGIN RSA'` prints `0`.

## Automated checks

```bash
make fmt && make lint-go lint-js lint-css lint-templates
make generate-swagger && make swagger-validate
go test ./models/app/... ./services/app/... ./models/perm/access/... ./services/auth/...
make test-integration#TestApp       # †; repeat with GITEA_TEST_DATABASE=mysql, pgsql, mssql
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e   # †
```

The most important ones are the route test described in [contracts/permissions.md](./contracts/permissions.md#test-obligation) and one table-driven test that runs the same out-of-scope requests over API, Git, LFS and packages with an installation token and a user token (SC-005).
