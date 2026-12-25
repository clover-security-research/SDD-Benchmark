# Quickstart: validating Gitea Apps

A run guide for proving the feature end to end. Contracts: [rest-api.md](contracts/rest-api.md), [permissions.md](contracts/permissions.md), [web-routes.md](contracts/web-routes.md), [events.md](contracts/events.md). Entities: [data-model.md](data-model.md).

## Prerequisites

- Toolchain from `docs/build-setup.md`; Git LFS installed (integration tests need it).
- `make build` succeeds. SQLite is enough locally.

## Automated checks

```bash
make fmt
make lint-go
make lint-templates
make generate-swagger && make swagger-validate
make test-migration

# unit tests of the new packages
go test ./models/app/... ./services/app/... ./models/perm/access/...

# integration tests (one file per story, names start with TestApp)
make test-integration#TestApp

# the one e2e flow (install screen)
GITEA_TEST_E2E_FLAGS='tests/e2e/apps.test.ts' make test-e2e
```

Expected: all pass; `git status` shows no swagger drift.

## Manual walk-through

Start an instance (`make watch` or `./gitea web`) with the default `[apps]` settings, and prepare: users `priya` (developer), `marcus` (owner of organization `halvard`), `lena` (member of `halvard` with write on `billing-api`, read on `ledger`), private repositories `halvard/billing-api`, `halvard/ledger`, `halvard/payroll`, and a webhook receiver you control (must be allowed by `[security] ALLOWED_HOST_LIST` if it is on a local address).

### 1. Register an app and a key (Story 1)

1. As `priya`: **Settings → Apps → New app**, name `ReleaseDesk`, permissions *contents: read*, *releases: write*, event *push*, public.
2. Generate a key; a `.pem` downloads once.

Expect: App ID and client credentials shown; user `releasedesk[bot]` exists, cannot sign in, is not counted in the admin dashboard's user count; a third key is refused; reloading the page shows fingerprints only.

### 2. Install on selected repositories (Story 2)

As `marcus`: open `/-/apps/releasedesk` → **Install** → `halvard` → *Selected repositories*: `billing-api`, `ledger` → confirm.

Expect: plain-language permission and event list before confirming; redirect to the callback address with `installation_id`; as `lena` (not an owner) the install screen for `halvard` is refused.

### 3. Authenticate and work as the bot (Story 3)

```bash
JWT=$(…sign {"iss": <app id>, "iat": now, "exp": now+540} with the .pem, RS256…)
curl -H "Authorization: Bearer $JWT" $GITEA/api/v1/app/installations
TOKEN=$(curl -X POST -H "Authorization: Bearer $JWT" $GITEA/api/v1/app/installations/$ID/access_tokens | jq -r .token)
curl -H "Authorization: Bearer $TOKEN" $GITEA/api/v1/installation/repositories
```

Expect, with `$TOKEN`:

| Request | Result |
|---|---|
| create a release in `halvard/billing-api` | `201`, author `releasedesk[bot]` |
| `git clone` `halvard/billing-api` over HTTP (password = token) | works |
| `git push` to `halvard/billing-api` | refused |
| `GET /repos/halvard/payroll` | `404` |
| `POST /user/repos`, `GET /user/keys`, `POST /repos/halvard/billing-api/hooks` | `403` |
| `$JWT` on `GET /repos/halvard/billing-api` | `401` |
| `$TOKEN` on `GET /app` | `401` |
| a JWT naming this app but signed with another app's key | `401` |
| token request with `"repositories": ["payroll"]` or `"permissions": {"contents": "write"}` | `422` |

### 4. Suspend takes effect at once (Story 4)

As `marcus`, **Suspend** the installation, then repeat any successful request from step 3 with the same `$TOKEN`.

Expect: `401` on API and Git; a new token request answers `403 installation is suspended`; after **Unsuspend** the old token stays refused and a new one works. Remove `ledger` from the selection: the next request to `ledger` with a still-valid token is refused.

### 5. Events (Story 5)

Push to `billing-api` and to `payroll`.

Expect: exactly one signed `push` delivery (for `billing-api`) containing `installation.id`; `installation` / `created` was delivered at install; **Recent deliveries** lists both with outcomes and can redeliver. Point the webhook address at `http://127.0.0.1:…` without an allow entry: the delivery is recorded as *blocked*.

### 6. Act for a user (Story 6)

Run the OAuth2 authorization-code flow with the app's client ID, secret and callback address as `lena`.

Expect: consent names ReleaseDesk and `priya`; with the user token, listing covers `billing-api` and `ledger` only; creating a release succeeds on `billing-api` (author `lena`, **via ReleaseDesk**) and is refused on `ledger`; `GET /user/emails` and `GET /notifications` are `403`; revoking under **Settings → Applications** makes the next request `401`.

### 7. Manifest (Story 7)

From a page on another origin, submit a form to `/-/apps/manifest` with a `manifest` field (see [web-routes.md](contracts/web-routes.md)).

Expect: sign-in if needed, then a confirmation page listing every value; nothing exists until **Create app**; after it, redirect to `redirect_url?code=…`; `POST /api/v1/app-manifests/{code}/conversions` returns credentials once and `404` the second time or after 10 minutes. A `logo_url` on a private address shows *not permitted* and no response content.

### 8. Permission change (Story 8)

As `priya`, raise *contents* to *write*.

Expect: `marcus` gets an in-app notification and an e-mail; the installation page marks the line **Updated**; a new token still has *contents: read* until `marcus` clicks **Approve**. Lower *releases* to *read*: an already-issued token can no longer create a release.

### 9. Administration (Story 9)

As a site administrator: **Site administration → Apps** lists the app; **Suspend** refuses all its credentials everywhere. Set `[apps] ENABLED = false` and restart: app pages are `404`, every credential from the steps above is refused, no deliveries are sent, and the data is still there after re-enabling. With `[audit] RECORD_OUTPUT = database`, the audit log shows the registration, installation, token issue and suspension without any secret.
