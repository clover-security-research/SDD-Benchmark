# Contract: Credentials

Decisions: [R6](../research.md#r6-app-assertions), [R7](../research.md#r7-installation-tokens), [R8](../research.md#r8-user-tokens).

## App assertion

`Authorization: Bearer <JWT>`; accepted only on `/api/v1/app` and `/api/v1/app/…`.

| Part | Value |
|---|---|
| Header `alg` | `RS256` |
| Header `kid` | Fingerprint of an active key of the app, for example `SHA256:…` |
| `iss` | App ID, as string or number |
| `iat` | Issue time; at most 60 s in the future |
| `exp` | At most 10 minutes after `iat`; valid until 60 s after it |

All five are required. Any failure gives `401` with the message `invalid app assertion`; the reason is logged at debug level without the assertion. A correct assertion of a suspended app gives `403`.

## Installation token

Prefix `gai_`. Issued by [`POST /app/installations/{id}/access_tokens`](./rest-api.md#issue-an-installation-token).

| Client | Use |
|---|---|
| REST API | `Authorization: Bearer <token>` or `token <token>` |
| Git, LFS | Basic, any username, token as password |
| Package clients | As a personal access token for that registry |

Lifetime: `INSTALLATION_TOKEN_LIFETIME`, at most one hour. Not accepted as a query parameter.

## User token

Standard authorization-code flow of the Gitea OAuth2 provider.

| Step | Endpoint | App-specific behaviour |
|---|---|---|
| Authorize | `GET /login/oauth/authorize` | `redirect_uri` must equal a registered callback URL. `scope` is ignored |
| Exchange, refresh | `POST /login/oauth/access_token` | Client ID and secret required. `expires_in` follows `USER_TOKEN_LIFETIME` |
| Identity | `GET /login/oauth/userinfo` | Subject, username, display name, avatar and profile URL; never email or groups |
| Introspect | `POST /login/oauth/introspect` | Inactive if the app is suspended |

The refresh token lasts 30 days. Revoking the app in *Settings → Applications* deletes the grant and ends both. A refresh succeeds while only a single installation is suspended; the new token still does not reach that account.

## Where credentials are accepted

| Endpoint | Assertion | Installation token | User token | Session or personal token |
|---|---|---|---|---|
| `/api/v1/app…` | yes | no | no | no |
| `/api/v1/installation/…` | no | yes | no | no |
| Routes in [permissions.md](./permissions.md) | no | yes | yes | as today |
| App and installation management | no | no | no | yes |
| `/api/v1/app-manifests/{code}/conversions` | credentials ignored; the code is the authorization | | | |
