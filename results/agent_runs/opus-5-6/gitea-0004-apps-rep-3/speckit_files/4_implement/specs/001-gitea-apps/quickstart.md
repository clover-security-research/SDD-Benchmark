# Quickstart: Validating Gitea Apps

Details: [REST](contracts/rest-api.md), [webhooks](contracts/webhooks.md), [manifest](contracts/manifest.md), [data model](data-model.md).

## Setup

```bash
make build
./gitea web            # development instance, http://localhost:3000
```

In `app.ini`, set `[security] ALLOWED_HOST_LIST = loopback` to receive webhooks locally, and `[audit]` recording as described in `app.example.ini`.

Create users `priya`, `marcus` and `lena`, organization `halvard` owned by `marcus`, private repositories `billing-api`, `payroll` and `other`, and a public repository `site`. Give `lena` write on `billing-api` and read on `payroll`.

Signing helper:

```bash
b64() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
jwt() { # app id, key id, pem file
  local n h p; n=$(date +%s)
  h=$(printf '{"alg":"RS256","typ":"JWT","kid":"%s"}' "$2" | b64)
  p=$(printf '{"iss":"%s","iat":%d,"exp":%d}' "$1" "$((n-30))" "$((n+300))" | b64)
  printf '%s.%s.%s' "$h" "$p" "$(printf '%s.%s' "$h" "$p" | openssl dgst -sha256 -sign "$3" -binary | b64)"
}
API=http://localhost:3000/api/v1
```

## 1. Register (US1)

As `priya`, register public app `releasedesk` with *contents: read*, *releases: write*, event `push`; generate a key.

```bash
curl -s -H "Authorization: Bearer $(jwt $APP $KID key.pem)" $API/app
```

Expect 200. Then expect 401 for: another app's id as `iss`, a deleted key, an `exp` more than 10 minutes after `iat`, and the JWT sent to `$API/user`. A third key is refused.

## 2. Install and use a token (US2, US3)

As `marcus`, install on `billing-api` only (expect a redirect to the callback URL with `installation_id`).

```bash
TOKEN=$(curl -s -X POST -H "Authorization: Bearer $(jwt $APP $KID key.pem)" $API/app/installations/$INST/access_tokens | jq -r .token)
git clone http://x-access-token:$TOKEN@localhost:3000/halvard/billing-api.git
```

| Action with `$TOKEN` | Expected |
|---|---|
| Create a release on `billing-api` | 201, author `releasedesk[bot]` |
| Push to `billing-api` | refused |
| Clone or read `payroll` | refused |
| `git -c http.extraHeader="Authorization: Bearer $TOKEN" ls-remote http://localhost:3000/halvard/site.git` | refused |
| `GET /repos/search`, `GET /installation/repositories` | only `billing-api` |
| `GET /repos/halvard/billing-api/hooks`, `GET /notifications` | 403 |
| Token request with `{"permissions":{"contents":"write"}}` or `{"repositories":["payroll"]}` | 422 |

Git asks a public repository without credentials first, so a plain `git clone` of `site` succeeds anonymously and does not use the token.

## 3. Stop it (US4)

Suspend the installation, then repeat any request above, including the clone: 401. Unsuspend: the old token still fails and a new one works. Remove `billing-api` from the selection: the new token gets 404. Repeat with instance-wide suspension.

## 4. Act for a user (US5)

Select `billing-api` and `payroll`, raise the app to *contents: write*, approve as `marcus`, and authorize as `lena`. With her token: writing to `billing-api` works and shows "via ReleaseDesk"; writing to `payroll` and reading `other` are refused. Use a refresh token twice: the second use fails and ends the authorization. Authorize as a site administrator: `/admin/*` is refused.

## 5. Events (US6)

Point the webhook at a local listener. Push to `billing-api`: one signed delivery with `installation`. The first delivery follows within 10 seconds (SC-008; 0.4 seconds at most in ten pushes on a development machine). Push to `other`: none. Stop the listener, push, suspend and unsuspend: the event is not sent and not listed.

## 6. Consent and manifest (US7, US8)

Add *issues: write*: `marcus` gets a notification and an email, new tokens lack it until he approves. Change the app again while his approval page is open: his approval is rejected and the page reloads.

Serve an HTML form from another port that posts a manifest. Expect the confirmation page, a redirect with `code`, one successful exchange and 404 on the second. With `logo_url` set to an address that is not allowed, expect the uniform message and no request at the target.

## 7. Remaining stories

- US9: as a repository admin, open **Settings > Apps**, request an app twice; owners are notified once.
- US10: add `releasedesk[bot]` to a push allowlist, push with a *contents: write* token, uninstall, and check that the entry is gone.
- US11: set `ALLOW_USER_APPS = false`, then `ENABLED = false`, and check that every credential is refused.

## Automated checks

```bash
go test ./models/app/... ./services/app/... ./models/perm/access/...
make test-integration#TestApp
make test-migration
GITEA_TEST_E2E_FLAGS='tests/e2e/app.test.ts' make test-e2e
make generate-swagger swagger-validate
make fmt lint-go lint-templates lint-js
```

Existing OAuth2, access token, deploy token and webhook tests must pass unchanged (SC-011).
