# Contract: App authentication and credentials

## App assertion (JWT)

Sent as `Authorization: Bearer <jwt>` to the app-identity endpoints only.

| Part | Requirement |
|---|---|
| Header `alg` | `RS256` only; anything else → 401 |
| Header `kid` | optional; if present must equal the fingerprint of an active key of the app in `iss` |
| `iss` | App ID as decimal string (client ID also accepted) |
| `iat` | ≤ now + 60 s |
| `exp` | > now and `exp - iat` ≤ 600 s |
| Signature | verified against active keys of the `iss` app only (≤ 2) |

Rejected also when: app instance-wide suspended, `[apps] ENABLED=false`, key deleted. Error: `401 {"message": "invalid app assertion"}` without detail of which check failed (details go to the trace log).

The assertion is rejected on every other endpoint, Git, LFS and packages (the `AppAssertion` auth method is registered only on the `/api/v1/app` group, and the other auth methods ignore JWTs whose `iss` is not the instance).

## Installation token

- Format: `gta_` + 40 hex characters.
- Accepted as `Authorization: token <t>`, `Authorization: Bearer <t>`, or HTTP Basic (`x-access-token:<t>` or `<anything>:<t>`) on REST API, Git over HTTP, LFS and package registries.
- Doer: the app bot account `<slug>[bot]`.
- Rejected (401) on `/api/v1/app/*` endpoints.
- Lifetime: `[apps] INSTALLATION_TOKEN_EXPIRATION` (default and max 1 h).
- Each request re-checks: token row exists and not expired, installation active, repository in token set ∩ current selection ∩ owned by installation account, permission = min(token, installation, app).

## User-to-server token

- Obtained through the existing OAuth2 authorization-code flow at `/login/oauth/authorize` and `/login/oauth/access_token` with the app's client ID/secret and a registered callback address.
- Access token: JWT signed by the instance, lifetime `[apps] USER_TOKEN_EXPIRATION` (default 8 h). Refresh token valid 30 days.
- Doer: the authorizing user, marked as acting via the app.
- Reach: repositories covered by an active installation of the app and visible to the user; permission = min(user, installation).
- Revoked immediately when the user revokes the grant in **Settings → Applications**, the installation is suspended/removed, or the app is suspended/deleted.

## Manifest code

- Format: 40 hex characters, single use, 10 minutes, stored hashed.
- Exchanged without authentication at `POST /api/v1/app-manifests/{code}/conversions`.
