# Quickstart: validating Gitea Apps

How to prove the feature works end to end. Interfaces are in [contracts/](contracts/), entities in [data-model.md](data-model.md).

## Prerequisites

- Build and development setup per `docs/build-setup.md` and `docs/development.md` (`make build`, SQLite is enough).
- Git LFS installed for integration tests (`docs/testing.md`).
- For manual runs: `openssl` and `curl`, a local instance (`make watch` or `./gitea web`) with an administrator, a second user, and an organization `halvard` with two private repositories.
- For webhook and logo checks against local test servers, allow them explicitly, since private and loopback addresses are denied by default:

  ```ini
  [security]
  ALLOWED_HOST_LIST = loopback
  ```

## Automated checks

```bash
make fmt
make lint-go lint-js lint-css lint-templates
make generate-swagger && make swagger-validate
make test-migration

go test -run '^TestApp' ./models/app/ ./services/app/... ./services/auth/ ./models/perm/access/
make test-integration#TestApp
GITEA_TEST_E2E_FLAGS='tests/e2e/app-install.test.ts' make test-e2e
```

Expected: all pass. The integration suite name prefix `TestApp` covers the scenarios below.

## Manual scenarios

### 1. Register, key, first token (US1, US3, SC-001)

1. As a user open **Settings → Apps → New app**, name it `ReleaseDesk`, set permissions *contents: read*, *releases: write*, a callback address, save.
   Expect: App ID, client ID and bot account `releasedesk[bot]` shown.
2. **Generate a key**. Expect: one download of a PEM file; afterwards only the fingerprint is shown. A third key is refused while two exist.
3. Install the app on your own account with *Selected repositories*.
4. Create an assertion and request a token:

   ```bash
   now=$(date +%s)
   b64() { openssl base64 -A | tr '+/' '-_' | tr -d '='; }
   head=$(printf '{"alg":"RS256","typ":"JWT"}' | b64)
   body=$(printf '{"iss":"%s","iat":%s,"exp":%s}' "$APP_ID" "$now" "$((now+300))" | b64)
   sig=$(printf '%s.%s' "$head" "$body" | openssl dgst -sha256 -sign releasedesk.pem | b64)
   JWT="$head.$body.$sig"

   curl -s -H "Authorization: Bearer $JWT" "$GITEA/api/v1/app/installations"
   curl -s -X POST -H "Authorization: Bearer $JWT" "$GITEA/api/v1/app/installations/$INSTALLATION_ID/access_tokens"
   ```

   Expect: the installation is listed; a `gtis_…` token with `expires_at` at most one hour ahead.
5. With the token: create a release on a selected repository (201, author `releasedesk[bot]`); read its issues (refused); read a private repository outside the selection (404); `GET /api/v1/user/keys` (403); `git clone` a selected repository over HTTP with the token as password (works); `git push` (refused, *contents* is read).

### 2. Assertions are bound to their app (US3-2/3/4)

Register a second app. Sign an assertion with the second app's key but `iss` of the first; also try `exp` 20 minutes ahead, an expired one, and one signed with a deleted key. Expect the same 401 for each. Request a token for the first app's installation with the second app's valid assertion: 404.

### 3. Stop button (US4, US10, SC-003)

Issue a token, then **Suspend** on the installation page. Expect: the next API call and `git fetch` with that token fail; a new token request returns 403; the app receives `installation` / `suspend` and nothing afterwards. **Unsuspend** restores access. Repeat with **Site administration → Apps → Suspend**: assertions are rejected too.

### 4. Owner approval of increases (US7)

Add *issues: write* and the `issue_comment` event to the app. Expect: organization owners get an e-mail and a notification; the installation page marks both lines **Updated**; a new token still lacks `issues`. After **Accept**, a new token carries `issues: write`. Lower *releases* to read: the existing token can no longer create a release.

### 5. Events (US5)

Point the app's webhook at a local receiver, subscribe to `release`, publish a release in a selected and in a non-selected repository. Expect exactly one delivery, with `installation.id`, and a valid `X-Hub-Signature-256` for the webhook secret. Stop the receiver, publish again: the failure appears under **Recent deliveries** and **Redeliver** succeeds once the receiver is back.

### 6. Acting for a user (US6, SC-006)

As a member with write access to one covered repository and read access to another, run the authorization-code flow with the app's client ID, secret and callback address. Expect a consent page "ReleaseDesk wants to act on your behalf", `expires_in` 28800 and a refresh token. With the token: a release on the writable repository is created with the member as author and a **via ReleaseDesk** label; on the read-only repository it is refused; an uncovered repository the member can write to is refused; `GET /api/v1/user/emails` is refused. Revoke under **Settings → Applications**: the next call fails.

### 7. Manifest and logo (US8, SC-007)

1. Serve an HTML form on another origin that posts the example manifest from [contracts/web-ui.md](contracts/web-ui.md) to `/-/apps/manifest` with `state=abc`.
   Expect: a confirmation page listing every value and the redirect address; no app exists yet.
2. Click **Create app**, then exchange the `code` from the redirect:

   ```bash
   curl -s -X POST "$GITEA/api/v1/app-manifests/$CODE/conversions"
   ```

   Expect: identifiers, client secret, webhook secret and private key once; a second call returns 404.
3. Logo cases, with `ALLOWED_HOST_LIST` empty: `logo_url` of `http://127.0.0.1:3000/…`, of the instance's own address, and of a public URL that redirects to `http://169.254.169.254/` → "This address is not allowed." and no request reaches the target (check its access log). A public URL returning 404 `text/html` → status and content type shown, no page content. A valid PNG → shown at 256×256 from `/avatars/…`.
4. Post the confirm request from the other origin with the user's browser: refused.

### 8. Repository admins and branch protection (US9)

As a repository admin (not an owner) open **Settings → Apps**: only installations covering this repository are listed. Add `releasedesk[bot]` to the push allowlist of a protected branch; with a token carrying *contents: write* the bot can push; after removing the repository from the selection the push is refused. A bot of an app that does not cover the repository is not offered.

### 9. Audit and statistics (US10, SC-011)

With `[audit] RECORD_OUTPUT = database`, repeat scenarios 1 and 3 and open the audit log of the account: app created, key created, installation created, token issued, installation suspended appear with actor and details; no secret, key or token value appears. **Site administration** shows counts of apps, active installations, tokens issued and the delivery success rate.
